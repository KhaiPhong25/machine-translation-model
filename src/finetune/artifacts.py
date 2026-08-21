"""Create the compact adapter artifact uploaded to Hugging Face"""

import csv
import json
from pathlib import Path

from src.common.utils import write_json


def _write_training_logs(adapter_dir: Path, log_history: list[dict]) -> None:
    write_json(adapter_dir / "training_log.json", log_history)

    preferred_columns = [
        "step",
        "epoch",
        "loss",
        "eval_loss",
        "learning_rate",
        "grad_norm",
        "train_runtime",
        "train_samples_per_second",
        "train_steps_per_second",
        "eval_runtime",
        "eval_samples_per_second",
        "eval_steps_per_second",
    ]
    available_columns = {
        key for event in log_history for key in event
    }
    columns = [
        column for column in preferred_columns if column in available_columns
    ]
    columns.extend(sorted(available_columns - set(columns)))

    csv_path = adapter_dir / "training_log.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        if not columns:
            return
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for event in log_history:
            writer.writerow(
                {
                    key: (
                        json.dumps(value, ensure_ascii=False, default=str)
                        if isinstance(value, (dict, list, tuple))
                        else value
                    )
                    for key, value in event.items()
                }
            )


def save_adapter_artifact(
    *, trainer, tokenizer, output_dir: Path, metadata: dict, epochs: int,
    base_model: str
) -> Path:
    adapter_dir = output_dir / "best_adapter"
    trainer.save_model(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    write_json(adapter_dir / "training_metadata.json", metadata)
    _write_training_logs(adapter_dir, list(trainer.state.log_history))

    model_card = f"""---
base_model: {base_model}
library_name: peft
pipeline_tag: translation
language:
- en
- vi
tags:
- lora
- medical-translation
- medev
---

# MedEV MADLAD-400 3B LoRA

English-to-Vietnamese medical translation adapter trained for {epochs} epochs
on 80,000 MedEV pairs using BF16. The best checkpoint was selected by
validation loss on 10,000 held-out pairs.

Load this PEFT adapter on top of `{base_model}`. Evaluation artifacts are in
the `evaluations/` folder of this repository. Full Trainer history is stored
in `training_log.json` and `training_log.csv`.
"""
    (adapter_dir / "README.md").write_text(model_card, encoding="utf-8")
    return adapter_dir
