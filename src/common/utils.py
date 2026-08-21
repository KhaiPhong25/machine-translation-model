"""Small validation, naming, and Hugging Face helpers"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


EXPECTED_ROWS = {
    "train.jsonl": 80_000,
    "valid.jsonl": 10_000,
    "test.jsonl": 10_000,
}


def hf_token() -> str:
    token = os.environ.get("HF_TOKEN")
    if not token:
        raise RuntimeError(
            "The root .env file must contain a write-capable HF_TOKEN"
        )
    return token


def validate_packaged_data(
    required_files: tuple[str, ...], data_root: str = "/data"
) -> None:
    for filename in required_files:
        path = Path(data_root) / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing packaged dataset: {path}")
        with path.open("r", encoding="utf-8") as handle:
            actual_rows = sum(1 for _ in handle)
        expected_rows = EXPECTED_ROWS[filename]
        if actual_rows != expected_rows:
            raise ValueError(
                f"Unexpected row count for {filename}: {actual_rows:,}; "
                f"expected {expected_rows:,}"
            )


def safe_name(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip("-") or "run"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, default=str)


def upload_folder(
    *, repo_id: str, folder: Path, path_in_repo: str, private: bool, message: str,
    preserve_remote_readme: bool = False
) -> None:
    from huggingface_hub import HfApi

    api = HfApi(token=hf_token())
    api.create_repo(
        repo_id=repo_id,
        repo_type="model",
        private=private,
        exist_ok=True,
    )
    ignore_patterns = None
    if preserve_remote_readme and api.file_exists(
        repo_id=repo_id, filename="README.md", repo_type="model"
    ):
        ignore_patterns = ["README.md"]
    api.upload_folder(
        repo_id=repo_id,
        repo_type="model",
        folder_path=str(folder),
        path_in_repo=path_in_repo,
        commit_message=message,
        ignore_patterns=ignore_patterns,
    )


def upload_file(
    *, repo_id: str, local_path: Path, path_in_repo: str,
    private: bool, message: str
) -> None:
    from huggingface_hub import HfApi

    api = HfApi(token=hf_token())
    api.create_repo(
        repo_id=repo_id,
        repo_type="model",
        private=private,
        exist_ok=True,
    )
    api.upload_file(
        repo_id=repo_id,
        repo_type="model",
        path_or_fileobj=str(local_path),
        path_in_repo=path_in_repo,
        commit_message=message,
    )
