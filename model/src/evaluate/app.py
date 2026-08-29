"""Evaluate either the untouched base model or one Hugging Face LoRA adapter"""

import json
from pathlib import Path

import modal

from src.common.fingerprint import config_fingerprint, sha256_file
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
    upload_file,
    upload_folder,
    utc_now,
    validate_packaged_data,
)
from src.evaluate.artifacts import (
    add_baseline_delta,
    load_compatible_baseline,
    save_evaluation,
)
from src.evaluate.generate import generate_translations
from src.evaluate.scoring import score_translations


app = modal.App("medev-evaluate-translation")


@app.function(
    image=image,
    gpu="H100",
    cpu=16.0,
    memory=65_536,
    timeout=90 * 60,
    volumes={VOLUME_MOUNT: volume},
    secrets=[hf_secret],
)
def evaluate_model(
    hf_repo_id: str,
    run_name: str,
    adapter_repo_id: str = "",
    batch_size: int = 32,
    max_source_length: int = 200,
    max_new_tokens: int = 200,
    num_beams: int = 4,
    private_repo: bool = True,
    upload_predictions: bool = False,
) -> str:
    import torch
    import transformers
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    if not torch.cuda.is_available():
        raise RuntimeError("This job requires a CUDA GPU")
    if min(batch_size, max_new_tokens, num_beams) < 1:
        raise ValueError("batch_size, max_new_tokens, and num_beams must be positive")

    validate_packaged_data(("test.jsonl",), DATA_MOUNT)
    token = hf_token()
    test_sha256 = sha256_file(Path(DATA_MOUNT) / "test.jsonl")
    comparison_config = {
        "base_model": BASE_MODEL,
        "test_sha256": test_sha256,
        "batch_size": batch_size,
        "max_source_length": max_source_length,
        "max_new_tokens": max_new_tokens,
        "num_beams": num_beams,
        "do_sample": False,
        "early_stopping": True,
        "metric_protocol": "sacrebleu-2.3.1_bleu-13a-exp_chrf6-word0",
    }
    experiment_fingerprint = config_fingerprint(comparison_config)
    baseline_metrics = None
    if adapter_repo_id:
        baseline_metrics = load_compatible_baseline(
            hf_repo_id, experiment_fingerprint
        )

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
    if adapter_repo_id:
        model = PeftModel.from_pretrained(model, adapter_repo_id, token=token)
    model = model.to("cuda").eval()

    dataset = load_dataset(
        "json", data_files=f"{DATA_MOUNT}/test.jsonl", split="train"
    )
    predictions, references = generate_translations(
        model=model,
        tokenizer=tokenizer,
        dataset=dataset,
        batch_size=batch_size,
        max_source_length=max_source_length,
        max_new_tokens=max_new_tokens,
        num_beams=num_beams,
    )
    metrics = {
        "run_name": run_name,
        "base_model": BASE_MODEL,
        "adapter_repo_id": adapter_repo_id or None,
        "test_rows": len(dataset),
        "test_sha256": test_sha256,
        "comparison_config": comparison_config,
        "experiment_fingerprint": experiment_fingerprint,
        **score_translations(predictions, references),
        "generation": {
            "batch_size": batch_size,
            "max_source_length": max_source_length,
            "max_new_tokens": max_new_tokens,
            "num_beams": num_beams,
            "do_sample": False,
        },
        "transformers_version": transformers.__version__,
        "torch_version": torch.__version__,
        "gpu": torch.cuda.get_device_name(0),
        "finished_at": utc_now(),
    }
    if baseline_metrics is not None:
        add_baseline_delta(metrics, baseline_metrics)

    safe_run = safe_name(run_name)
    result_dir = Path(VOLUME_MOUNT) / "evaluations" / safe_run
    result_dir.mkdir(parents=True, exist_ok=True)
    save_evaluation(
        result_dir=result_dir,
        metrics=metrics,
        dataset=dataset,
        predictions=predictions,
        references=references,
    )
    volume.commit()
    if upload_predictions:
        upload_folder(
            repo_id=hf_repo_id,
            folder=result_dir,
            path_in_repo=f"evaluations/{safe_run}",
            private=private_repo,
            message=f"Upload {run_name} MedEV evaluation",
        )
    else:
        upload_file(
            repo_id=hf_repo_id,
            local_path=result_dir / "metrics.json",
            path_in_repo=f"evaluations/{safe_run}/metrics.json",
            private=private_repo,
            message=f"Upload {run_name} MedEV metrics",
        )
    serialized_metrics = json.dumps(
        metrics, indent=2, ensure_ascii=False, default=str
    )
    print(serialized_metrics)
    print(
        f"Results: https://huggingface.co/{hf_repo_id}/tree/main/"
        f"evaluations/{safe_run}"
    )
    return serialized_metrics


def _run_from_settings(run_name: str, use_adapter: bool) -> None:
    settings = PipelineSettings.load()
    evaluate_model.remote(
        hf_repo_id=settings.hf_repo_id,
        run_name=run_name,
        adapter_repo_id=settings.hf_repo_id if use_adapter else "",
        batch_size=settings.generation_batch_size,
        max_source_length=settings.max_source_length,
        max_new_tokens=settings.generation_max_new_tokens,
        num_beams=settings.num_beams,
        private_repo=settings.private_repo,
        upload_predictions=settings.upload_predictions,
    )


@app.local_entrypoint()
def baseline() -> None:
    _run_from_settings(run_name="baseline", use_adapter=False)


@app.local_entrypoint()
def finetuned() -> None:
    _run_from_settings(run_name="finetuned", use_adapter=True)
