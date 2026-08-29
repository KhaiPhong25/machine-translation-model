"""HTTP client for a remotely hosted Hugging Face translation endpoint."""

from typing import Any

import httpx

from app.core.config import Settings
from app.modules.translations.exceptions import TranslationModelUnavailableError


class HuggingFaceEndpointTranslationEngine:
    """Call a dedicated Hugging Face Endpoint without loading model weights locally."""

    def __init__(self, settings: Settings) -> None:
        """Initialize endpoint configuration.

        Args:
            settings: Remote endpoint URL, credentials, and generation settings.
        """
        self._settings = settings

    async def translate(self, text: str) -> str:
        """Send an English text chunk to the remote endpoint for Vietnamese translation.

        Args:
            text: English source text that fits the configured chunk limit.

        Returns:
            Vietnamese text returned by the remote model handler.

        Raises:
            TranslationModelUnavailableError: If configuration, transport, or response is invalid.
        """
        endpoint_url = self._settings.translation_endpoint_url
        if not endpoint_url:
            raise TranslationModelUnavailableError(
                "Translation endpoint is not configured. Set HTK_TRANSLATION_ENDPOINT_URL."
            )
        headers = {"Content-Type": "application/json"}
        if self._settings.translation_endpoint_token:
            headers["Authorization"] = f"Bearer {self._settings.translation_endpoint_token}"
        if endpoint_url.rstrip("/").endswith("/translate"):
            headers["ngrok-skip-browser-warning"] = "true"
            payload = {
                "text": text,
                "max_new_tokens": self._settings.translation_max_new_tokens,
            }
        else:
            payload = {
                "inputs": text,
                "parameters": {
                    "target_language": "vi",
                    "max_new_tokens": self._settings.translation_max_new_tokens,
                },
            }
        try:
            async with httpx.AsyncClient(
                timeout=self._settings.translation_request_timeout_seconds
            ) as client:
                response = await client.post(endpoint_url, headers=headers, json=payload)
                response.raise_for_status()
                return extract_translated_text(response.json())
        except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError) as error:
            raise TranslationModelUnavailableError(
                "The remote translation endpoint is unavailable or returned an invalid response."
            ) from error


def extract_translated_text(payload: Any) -> str:
    """Extract text from custom-handler and standard translation response shapes.

    Args:
        payload: JSON data returned by the hosted endpoint.

    Returns:
        A non-empty Vietnamese translation.

    Raises:
        ValueError: If the response does not contain a supported non-empty translation field.
    """
    candidate: Any = payload
    if isinstance(candidate, list):
        candidate = candidate[0]
    if not isinstance(candidate, dict):
        raise ValueError("Translation response must be an object or a non-empty object list.")
    for field in ("translated_text_vi", "translation_text", "translated_text", "generated_text"):
        value = candidate.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip()
    raise ValueError("Translation response does not contain translated text.")
