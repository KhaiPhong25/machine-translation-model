"""Write predictions and optionally compare them with the stored baseline"""

import json
from pathlib import Path

from src.common.utils import hf_token, write_json


def load_compatible_baseline(
    hf_repo_id: str, experiment_fingerprint: str
) -> dict:
    from huggingface_hub import hf_hub_download

    baseline_path = hf_hub_download(
        repo_id=hf_repo_id,
        repo_type="model",
        filename="evaluations/baseline/metrics.json",
        token=hf_token(),
    )
    with Path(baseline_path).open("r", encoding="utf-8") as handle:
        baseline = json.load(handle)
    if baseline.get("experiment_fingerprint") != experiment_fingerprint:
        raise RuntimeError(
            "Baseline is not comparable with this run: test data or generation "
            "configuration changed. Re-run the baseline first."
        )
    return baseline


def add_baseline_delta(metrics: dict, baseline: dict) -> None:
    metrics["delta_vs_baseline"] = {
        "bleu": metrics["bleu"] - float(baseline["bleu"]),
        "chrf": metrics["chrf"] - float(baseline["chrf"]),
    }


def save_evaluation(
    *, result_dir: Path, metrics: dict, dataset, predictions, references
) -> None:
    write_json(result_dir / "metrics.json", metrics)
    with (result_dir / "predictions.jsonl").open("w", encoding="utf-8") as handle:
        for row, prediction, reference in zip(
            dataset, predictions, references, strict=True
        ):
            handle.write(
                json.dumps(
                    {
                        "id": row["id"],
                        "input": row["input"],
                        "prediction": prediction,
                        "reference": reference,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
