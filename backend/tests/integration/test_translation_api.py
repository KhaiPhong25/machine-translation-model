"""Integration tests for the authenticated translation API route."""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi import status
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.modules.auth.dependencies import get_authenticated_user
from app.modules.translations.dependencies import (
    get_translation_pdf_renderer,
    get_translation_service,
)
from app.modules.translations.exceptions import TranslationModelUnavailableError
from app.modules.translations.schemas import (
    TextTranslationResponse,
    TranslationListItem,
    TranslationListQuery,
    TranslationListResponse,
    TranslationResponse,
)


class TranslationServiceStub:
    """Controlled translation-service substitute for HTTP route integration tests."""

    def __init__(self) -> None:
        self.article_id: uuid.UUID | None = None
        self.user_id: uuid.UUID | None = None
        self.error: Exception | None = None

    async def translate_text(self, text: str) -> TextTranslationResponse:
        """Return a deterministic immediate text translation."""
        if self.error is not None:
            raise self.error
        return TextTranslationResponse(
            original_text_en=text,
            translated_text_vi="Bản dịch tiếng Việt.",
            model_id="NguyenAn05/MedEV-MADLAD400-3B-LoRA",
            chunks_translated=1,
        )

    async def translate_article(
        self, user_id: uuid.UUID, article_id: uuid.UUID
    ) -> TranslationResponse:
        """Return a deterministic translation or configured model error."""
        self.article_id = article_id
        self.user_id = user_id
        if self.error is not None:
            raise self.error
        return TranslationResponse(
            id=uuid.uuid4(),
            article_id=article_id,
            article_title="Source article",
            original_text_en="English source.",
            translated_text_vi="Bản dịch tiếng Việt.",
            model_id="NguyenAn05/MedEV-MADLAD400-3B-LoRA",
            chunks_translated=1,
            created_at=datetime.now(UTC),
        )

    async def get_translation(
        self, user_id: uuid.UUID, translation_id: uuid.UUID
    ) -> TranslationResponse:
        """Return a deterministic owner-scoped translation for retrieval and PDF tests."""
        self.user_id = user_id
        return TranslationResponse(
            id=translation_id,
            article_id=uuid.uuid4(),
            article_title="Source article",
            original_text_en="English source.",
            translated_text_vi="Bản dịch tiếng Việt.",
            model_id="NguyenAn05/MedEV-MADLAD400-3B-LoRA",
            chunks_translated=1,
            created_at=datetime.now(UTC),
        )

    async def list_translations(
        self, user_id: uuid.UUID, query: TranslationListQuery
    ) -> TranslationListResponse:
        """Return one deterministic history item for the authenticated user."""
        self.user_id = user_id
        record = TranslationListItem(
            id=uuid.uuid4(),
            article_id=uuid.uuid4(),
            article_title="Source article",
            translated_text_vi="Bản dịch tiếng Việt.",
            model_id="NguyenAn05/MedEV-MADLAD400-3B-LoRA",
            created_at=datetime.now(UTC),
        )
        return TranslationListResponse(
            items=[record],
            page=query.page,
            page_size=query.page_size,
            total_items=1,
            total_pages=1,
        )


class PdfRendererStub:
    """Return recognizable PDF bytes without loading WeasyPrint during route tests."""

    def render(self, _: TranslationResponse) -> bytes:
        """Return valid PDF signature bytes for HTTP response validation."""
        return b"%PDF-1.7 test"


@pytest.fixture
async def translation_client() -> AsyncIterator[tuple[AsyncClient, TranslationServiceStub]]:
    """Provide a client with authenticated request and model-service boundaries controlled."""
    service = TranslationServiceStub()
    app.dependency_overrides[get_translation_service] = lambda: service
    app.dependency_overrides[get_translation_pdf_renderer] = PdfRendererStub
    app.dependency_overrides[get_authenticated_user] = lambda: SimpleNamespace(id=uuid.uuid4())
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client, service
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_translate_article_returns_model_output(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, service = translation_client
    article_id = uuid.uuid4()

    response = await client.post(f"/api/v1/articles/{article_id}/translate")

    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["article_id"] == str(article_id)
    assert payload["article_title"] == "Source article"
    assert payload["translated_text_vi"] == "Bản dịch tiếng Việt."
    assert payload["chunks_translated"] == 1
    assert payload["id"]
    assert payload["created_at"]
    assert service.article_id == article_id


@pytest.mark.asyncio
async def test_translate_free_form_text_returns_model_output(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, _ = translation_client

    response = await client.post(
        "/api/v1/translations/translate", json={"text": "English medical text."}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["original_text_en"] == "English medical text."
    assert response.json()["translated_text_vi"] == "Bản dịch tiếng Việt."


@pytest.mark.asyncio
async def test_translate_free_form_text_rejects_empty_input(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, _ = translation_client

    response = await client.post("/api/v1/translations/translate", json={"text": ""})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio
async def test_get_translation_returns_saved_owner_result(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, service = translation_client
    translation_id = uuid.uuid4()

    response = await client.get(f"/api/v1/translations/{translation_id}")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["id"] == str(translation_id)
    assert service.user_id is not None


@pytest.mark.asyncio
async def test_list_translations_returns_authenticated_user_history(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, service = translation_client

    response = await client.get("/api/v1/translations?page=1&page_size=20")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["total_items"] == 1
    assert response.json()["items"][0]["article_title"] == "Source article"
    assert service.user_id is not None


@pytest.mark.asyncio
async def test_translate_article_hides_model_failures(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, service = translation_client
    service.error = TranslationModelUnavailableError(
        "The configured translation model is unavailable."
    )

    response = await client.post(f"/api/v1/articles/{uuid.uuid4()}/translate")

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json()["detail"] == "The configured translation model is unavailable."


@pytest.mark.asyncio
async def test_translate_article_rejects_invalid_article_identifier(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, _ = translation_client

    response = await client.post("/api/v1/articles/not-a-uuid/translate")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.asyncio
async def test_export_translation_pdf_is_downloadable(
    translation_client: tuple[AsyncClient, TranslationServiceStub],
) -> None:
    client, _ = translation_client
    translation_id = uuid.uuid4()

    response = await client.get(f"/api/v1/translations/{translation_id}/export.pdf")

    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == (
        f'attachment; filename="translation-{translation_id}.pdf"'
    )
    assert response.content.startswith(b"%PDF")
