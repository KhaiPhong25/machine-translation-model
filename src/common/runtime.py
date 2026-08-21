"""Modal image, Volume, and Secret definitions"""

from pathlib import Path

import modal


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE_MODEL = "google/madlad400-3b-mt"
VOLUME_NAME = "medev-madlad-volume"
VOLUME_MOUNT = "/vol"
DATA_MOUNT = "/data"


image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "torch==2.8.0",
        "transformers==4.57.3",
        "datasets==4.4.1",
        "peft==0.17.1",
        "accelerate==1.10.1",
        "sentencepiece==0.2.1",
        "sacrebleu==2.3.1",
        "huggingface_hub==0.36.0",
        "safetensors==0.6.2",
    )
    .env(
        {
            "HF_HOME": f"{VOLUME_MOUNT}/huggingface",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "TOKENIZERS_PARALLELISM": "false",
            "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
        }
    )
    .add_local_python_source("src", copy=True)
    .add_local_dir("data/processed", remote_path=DATA_MOUNT, copy=True)
)

volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
hf_secret = modal.Secret.from_dotenv(path=PROJECT_ROOT)
