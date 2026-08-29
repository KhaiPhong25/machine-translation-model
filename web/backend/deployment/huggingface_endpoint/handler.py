"""Custom Hugging Face Inference Endpoint handler for the MedEV MADLAD LoRA adapter."""

from typing import Any

import torch
from peft import PeftModel
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


class EndpointHandler:
    """Load the MADLAD base model and adapter on the hosted endpoint GPU."""

    def __init__(self, path: str) -> None:
        """Initialize the hosted base model and LoRA weights.

        Args:
            path: Local directory containing the deployed adapter repository.
        """
        self._tokenizer = AutoTokenizer.from_pretrained(path)
        base_model = AutoModelForSeq2SeqLM.from_pretrained(
            "google/madlad400-3b-mt",
            torch_dtype=torch.bfloat16,
        )
        self._model = PeftModel.from_pretrained(base_model, path).to("cuda").eval()

    def __call__(self, data: dict[str, Any]) -> dict[str, str]:
        """Translate input text to Vietnamese in the backend's remote-response contract."""
        text = data["inputs"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError("inputs must be a non-empty string")
        parameters = data.get("parameters", {})
        max_new_tokens = int(parameters.get("max_new_tokens", 200))
        encoded = self._tokenizer(f"<2vi> {text}", return_tensors="pt").to("cuda")
        with torch.inference_mode():
            generated = self._model.generate(**encoded, max_new_tokens=max_new_tokens)
        translated = self._tokenizer.batch_decode(generated, skip_special_tokens=True)[0].strip()
        return {"translated_text_vi": translated}
