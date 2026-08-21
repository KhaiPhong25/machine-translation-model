"""Deterministic fingerprints for cached data and comparable evaluations"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dataset_fingerprint(data_root: str, filenames: tuple[str, ...]) -> str:
    digest = hashlib.sha256()
    for filename in filenames:
        path = Path(data_root) / filename
        digest.update(filename.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sha256_file(path).encode("ascii"))
        digest.update(b"\0")
    return digest.hexdigest()


def tokenized_cache_path(
    volume_root: str,
    data_fingerprint: str,
    max_source_length: int,
    max_target_length: int,
) -> Path:
    name = (
        f"{data_fingerprint[:16]}-src{max_source_length}-tgt{max_target_length}"
    )
    return Path(volume_root) / "tokenized" / name


def config_fingerprint(payload: dict) -> str:
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
