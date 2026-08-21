"""Fine-tune one LoRA adapter for EN-to-VI medical translation"""

import json
from pathlib import Path

import modal

from src.common.fingerprint import dataset_fingerprint, tokenized_cache_path
from src.common.runtime import (
    BASE_MODEL,
    DATA_MOUNT,
    VOLUME_MOUNT,
    hf_secret,
    image,
    volume,
)
from src.common.settings import PipelineSettings
from src.common.utils import (
    hf_token,
    safe_name,
    upload_folder,
    utc_now,
    validate_packaged_data,
)
from src.finetune.artifacts import save_adapter_artifact
from src.finetune.data import load_tokenized_data
from src.finetune.monitor import GpuMonitor


app = modal.App("medev-finetune-lora")
SEED = 42


@app.function(
    image=image,
    gpu="H100",
    cpu=16.0,
    memory=65_536,
    timeout=4 * 60 * 60,
    volumes={VOLUME_MOUNT: volume},
    secrets=[hf_secret],
)
def finetune_lora(
    hf_repo_id: str,
    epochs: int = 3,
    learning_rate: float = 1e-4,
    train_batch_size: int = 32,
    eval_batch_size: int = 64,
    gradient_accumulation_steps: int = 1,
    max_source_length: int = 200,
    max_target_length: int = 200,
    lora_rank: int = 16,
    lora_alpha: int = 32,
    private_repo: bool = True,
) -> str:
    import torch
    import transformers
    from peft import LoraConfig, TaskType, get_peft_model
    from transformers import (
        AutoModelForSeq2SeqLM,
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        Seq2SeqTrainer,
        Seq2SeqTrainingArguments,
        set_seed,
    )

    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        raise RuntimeError("This job requires a CUDA GPU with BF16 support")
    if epochs < 1 or min(train_batch_size, eval_batch_size) < 1:
        raise ValueError("epochs and batch sizes must be positive")

    validate_packaged_data(("train.jsonl", "valid.jsonl"), DATA_MOUNT)
    token = hf_token()
    data_hash = dataset_fingerprint(
        DATA_MOUNT, ("train.jsonl", "valid.jsonl")
    )
    tokenized_path = tokenized_cache_path(
        VOLUME_MOUNT,
        data_hash,
        max_source_length,
        max_target_length,
    )
    if not (tokenized_path / "dataset_dict.json").is_file():
        raise FileNotFoundError(
            f"Missing CPU-tokenized dataset at {tokenized_path}. "
            "Run src.cache.app again after changing data or sequence lengths."
        )

    set_seed(SEED)
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.set_float32_matmul_precision("high")

    tokenizer = AutoTokenizer.from_pretrained(
        BASE_MODEL, token=token, local_files_only=True
    )
    model = AutoModelForSeq2SeqLM.from_pretrained(
        BASE_MODEL,
        token=token,
        local_files_only=True,
        torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
    )
    model.config.use_cache = False
    model = get_peft_model(
        model,
        LoraConfig(
            task_type=TaskType.SEQ_2_SEQ_LM,
            r=lora_rank,
            lora_alpha=lora_alpha,
            lora_dropout=0.05,
            target_modules=["q", "v"],
            bias="none",
        ),
    )
    model.print_trainable_parameters()
    tokenized = load_tokenized_data(tokenized_path)

    run_name = safe_name(hf_repo_id.split("/")[-1])
    output_dir = Path(VOLUME_MOUNT) / "training" / run_name
    args = Seq2SeqTrainingArguments(
        output_dir=str(output_dir / "checkpoints"),
        run_name=run_name,
        num_train_epochs=epochs,
        learning_rate=learning_rate,
        warmup_ratio=0.03,
        weight_decay=0.01,
        per_device_train_batch_size=train_batch_size,
        per_device_eval_batch_size=eval_batch_size,
        gradient_accumulation_steps=gradient_accumulation_steps,
        bf16=True,
        tf32=True,
        optim="adamw_torch_fused",
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=25,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        save_total_limit=3,
        predict_with_generate=False,
        report_to="none",
        seed=SEED,
        data_seed=SEED,
        group_by_length=True,
        dataloader_num_workers=12,
        dataloader_pin_memory=True,
        dataloader_persistent_workers=True,
        dataloader_prefetch_factor=4,
    )
    trainer = Seq2SeqTrainer(
        model=model,
        args=args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["validation"],
        processing_class=tokenizer,
        data_collator=DataCollatorForSeq2Seq(
            tokenizer=tokenizer,
            model=model,
            padding=True,
            pad_to_multiple_of=8,
        ),
    )
    torch.cuda.reset_peak_memory_stats()
    gpu_monitor = GpuMonitor()
    gpu_monitor.start()
    try:
        train_result = trainer.train()
    finally:
        gpu_monitor_stats = gpu_monitor.stop()
    model.config.use_cache = True

    metadata = {
        "base_model": BASE_MODEL,
        "hf_repo_id": hf_repo_id,
        "dataset": {"train": 80_000, "validation": 10_000},
        "data_fingerprint": data_hash,
        "tokenized_cache": str(tokenized_path),
        "precision": "bfloat16",
        "epochs": epochs,
        "learning_rate": learning_rate,
        "train_batch_size": train_batch_size,
        "validation_batch_size": eval_batch_size,
        "gradient_accumulation_steps": gradient_accumulation_steps,
        "effective_batch_size": train_batch_size * gradient_accumulation_steps,
        "max_source_length": max_source_length,
        "max_target_length": max_target_length,
        "lora": {
            "rank": lora_rank,
            "alpha": lora_alpha,
            "dropout": 0.05,
            "target_modules": ["q", "v"],
        },
        "best_checkpoint": trainer.state.best_model_checkpoint,
        "best_eval_loss": trainer.state.best_metric,
        "logged_events": len(trainer.state.log_history),
        "train_metrics": train_result.metrics,
        "transformers_version": transformers.__version__,
        "torch_version": torch.__version__,
        "gpu": torch.cuda.get_device_name(0),
        "peak_gpu_memory_gib": torch.cuda.max_memory_reserved() / 1024**3,
        "gpu_monitor": gpu_monitor_stats,
        "finished_at": utc_now(),
    }
    adapter_dir = save_adapter_artifact(
        trainer=trainer,
        tokenizer=tokenizer,
        output_dir=output_dir,
        metadata=metadata,
        epochs=epochs,
        base_model=BASE_MODEL,
    )
    volume.commit()
    upload_folder(
        repo_id=hf_repo_id,
        folder=adapter_dir,
        path_in_repo=".",
        private=private_repo,
        message="Upload best MedEV MADLAD-400 LoRA adapter",
        preserve_remote_readme=True,
    )
    serialized_metadata = json.dumps(
        metadata, indent=2, ensure_ascii=False, default=str
    )
    print(serialized_metadata)
    print(f"Adapter: https://huggingface.co/{hf_repo_id}")
    return serialized_metadata


@app.local_entrypoint()
def main() -> None:
    settings = PipelineSettings.load()
    finetune_lora.remote(
        hf_repo_id=settings.hf_repo_id,
        epochs=settings.epochs,
        learning_rate=settings.learning_rate,
        train_batch_size=settings.train_batch_size,
        eval_batch_size=settings.validation_batch_size,
        gradient_accumulation_steps=settings.gradient_accumulation_steps,
        max_source_length=settings.max_source_length,
        max_target_length=settings.max_target_length,
        lora_rank=settings.lora_rank,
        lora_alpha=settings.lora_alpha,
        private_repo=settings.private_repo,
    )
