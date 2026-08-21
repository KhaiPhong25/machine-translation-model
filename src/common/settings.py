"""Load non-secret pipeline settings from the repository root .env file"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _dotenv_values(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing {path}. Copy .env.example to .env and fill in HF_TOKEN/HF_REPO_ID."
        )
    values: dict[str, str] = {}
    for line_number, raw_line in enumerate(
        path.read_text(encoding="utf-8-sig").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            raise ValueError(f"Invalid .env line {line_number}: expected KEY=VALUE")
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if value[:1] == value[-1:] and value[:1] in {'"', "'"}:
            value = value[1:-1]
        values[key] = value
    values.update({key: value for key, value in os.environ.items() if value})
    return values


def _positive_int(values: dict[str, str], key: str, default: int) -> int:
    value = int(values.get(key, default))
    if value < 1:
        raise ValueError(f"{key} must be >= 1")
    return value


def _positive_float(values: dict[str, str], key: str, default: float) -> float:
    value = float(values.get(key, default))
    if value <= 0:
        raise ValueError(f"{key} must be > 0")
    return value


def _boolean(values: dict[str, str], key: str, default: bool) -> bool:
    raw = values.get(key, str(default)).strip().lower()
    if raw not in {"true", "false", "1", "0", "yes", "no"}:
        raise ValueError(f"{key} must be true or false")
    return raw in {"true", "1", "yes"}


def validate_hf_token() -> None:
    token = _dotenv_values(PROJECT_ROOT / ".env").get("HF_TOKEN", "").strip()
    if not token or token == "hf_your_write_token" or not token.startswith("hf_"):
        raise ValueError("Fill HF_TOKEN in the root .env before running Modal")


@dataclass(frozen=True)
class PipelineSettings:
    hf_repo_id: str
    private_repo: bool
    upload_predictions: bool
    epochs: int
    learning_rate: float
    train_batch_size: int
    validation_batch_size: int
    gradient_accumulation_steps: int
    max_source_length: int
    max_target_length: int
    lora_rank: int
    lora_alpha: int
    generation_batch_size: int
    generation_max_new_tokens: int
    num_beams: int

    @classmethod
    def load(cls) -> "PipelineSettings":
        values = _dotenv_values(PROJECT_ROOT / ".env")
        token = values.get("HF_TOKEN", "").strip()
        if not token or token == "hf_your_write_token" or not token.startswith("hf_"):
            raise ValueError("Fill HF_TOKEN in the root .env before running Modal")
        repo_id = values.get("HF_REPO_ID", "").strip()
        if not repo_id or "/" not in repo_id or "YOUR_HF_USERNAME" in repo_id:
            raise ValueError("HF_REPO_ID must look like username/repository")
        return cls(
            hf_repo_id=repo_id,
            private_repo=_boolean(values, "HF_PRIVATE_REPO", True),
            upload_predictions=_boolean(
                values, "HF_UPLOAD_PREDICTIONS", False
            ),
            epochs=_positive_int(values, "FINETUNE_EPOCHS", 3),
            learning_rate=_positive_float(values, "LEARNING_RATE", 1e-4),
            train_batch_size=_positive_int(values, "TRAIN_BATCH_SIZE", 32),
            validation_batch_size=_positive_int(
                values, "VALIDATION_BATCH_SIZE", 64
            ),
            gradient_accumulation_steps=_positive_int(
                values, "GRADIENT_ACCUMULATION_STEPS", 1
            ),
            max_source_length=_positive_int(
                values, "MAX_SOURCE_LENGTH", 200
            ),
            max_target_length=_positive_int(
                values, "MAX_TARGET_LENGTH", 200
            ),
            lora_rank=_positive_int(values, "LORA_RANK", 16),
            lora_alpha=_positive_int(values, "LORA_ALPHA", 32),
            generation_batch_size=_positive_int(
                values, "GENERATION_BATCH_SIZE", 32
            ),
            generation_max_new_tokens=_positive_int(
                values, "GENERATION_MAX_NEW_TOKENS", 200
            ),
            num_beams=_positive_int(values, "NUM_BEAMS", 4),
        )
