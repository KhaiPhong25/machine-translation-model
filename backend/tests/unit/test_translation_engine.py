"""Unit tests for the remote Hugging Face translation-endpoint client."""

from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.core.config import Settings
from app.modules.translations.engine import (
    HuggingFaceEndpointTranslationEngine,
    extract_translated_text,
)
from app.modules.translations.exceptions import TranslationModelUnavailableError


class FakeResponse:
    """Controlled HTTP response returned by the fake async client."""

    def __init__(self, payload: Any, status_error: Exception | None = None) -> None:
        self._payload = payload
        self._status_error = status_error

    def raise_for_status(self) -> None:
        """Raise the configured HTTP error, if any."""
        if self._status_error is not None:
            raise self._status_error

    def json(self) -> Any:
        """Return configured JSON data."""
        return self._payload


class FakeAsyncClient:
    """Async HTTP client replacement that records remote inference requests."""

    def __init__(self, response: FakeResponse) -> None:
        self.post = AsyncMock(return_value=response)

    async def __aenter__(self) -> "FakeAsyncClient":
        """Return the client as an async context manager."""
        return self

    async def __aexit__(self, *_: object) -> None:
        """Close the fake client context."""


@pytest.mark.asyncio
async def test_remote_engine_sends_authenticated_request_and_reads_custom_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = FakeAsyncClient(FakeResponse({"translated_text_vi": "Bản dịch."}))
    monkeypatch.setattr(
        "app.modules.translations.engine.httpx.AsyncClient", lambda **_: client
    )
    engine = HuggingFaceEndpointTranslationEngine(
        Settings(
            translation_endpoint_url="https://example.endpoints.huggingface.cloud",
            translation_endpoint_token="hf-secret",
            translation_max_new_tokens=123,
        )
    )

    translated = await engine.translate("English source.")

    assert translated == "Bản dịch."
    client.post.assert_awaited_once_with(
        "https://example.endpoints.huggingface.cloud",
        headers={"Content-Type": "application/json", "Authorization": "Bearer hf-secret"},
        json={
            "inputs": "English source.",
            "parameters": {"target_language": "vi", "max_new_tokens": 123},
        },
    )


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"translation_text": "Bản dịch tiêu chuẩn."}, "Bản dịch tiêu chuẩn."),
        ([{"generated_text": "Bản dịch danh sách."}], "Bản dịch danh sách."),
    ],
)
def test_extract_translated_text_supports_standard_endpoint_shapes(
    payload: Any, expected: str
) -> None:
    assert extract_translated_text(payload) == expected


@pytest.mark.asyncio
async def test_remote_engine_requires_an_endpoint_url() -> None:
    engine = HuggingFaceEndpointTranslationEngine(Settings(translation_endpoint_url=None))

    with pytest.raises(TranslationModelUnavailableError, match="ENDPOINT_URL"):
        await engine.translate("English source.")
