"""Unit tests for chunking and model orchestration in article translation."""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.modules.articles.service import ArticleService
from app.modules.translations.exceptions import (
    TranslationInputError,
    TranslationModelUnavailableError,
    TranslationNotFoundError,
)
from app.modules.translations.repository import TranslationRepository
from app.modules.translations.schemas import TranslationListQuery
from app.modules.translations.service import TranslationService, split_source_text


def test_split_source_text_preserves_order_and_enforces_word_limit() -> None:
    source = "One two three. Four five six. Seven eight."

    chunks = split_source_text(source, 3)

    assert chunks == ["One two three.", "Four five six.", "Seven eight."]
    assert " ".join(chunks).split() == source.split()


def test_split_source_text_limits_each_chunk_to_three_sentences() -> None:
    source = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."

    chunks = split_source_text(source, 100)

    assert chunks == [
        "Sentence one. Sentence two. Sentence three.",
        "Sentence four. Sentence five.",
    ]


@pytest.mark.asyncio
async def test_translation_service_translates_free_form_text_without_storing_it() -> None:
    repository = MagicMock(spec=TranslationRepository)
    engine = MagicMock()
    engine.translate = AsyncMock(side_effect=["Một hai ba.", "Bốn năm sáu."])
    service = TranslationService(
        MagicMock(spec=ArticleService), repository, engine, "model-id", chunk_word_limit=3
    )

    response = await service.translate_text("One two three. Four five six.")

    assert response.translated_text_vi == "Một hai ba.\n\nBốn năm sáu."
    assert response.chunks_translated == 2
    repository.create.assert_not_called()


@pytest.mark.asyncio
async def test_translation_service_translates_chunks_in_source_order() -> None:
    article_service = MagicMock(spec=ArticleService)
    article_service.get_article = AsyncMock(
        return_value=SimpleNamespace(
            title="Source article",
            authors=[],
            source_name=None,
            source_url=None,
            content_en="One two three. Four five six.",
            content_hash="a" * 64,
        )
    )
    repository = MagicMock(spec=TranslationRepository)
    translation_id = uuid.uuid4()
    repository.create = AsyncMock(
        side_effect=lambda entity: SimpleNamespace(
            **entity.__dict__, id=translation_id, created_at=datetime.now(UTC)
        )
    )
    engine = MagicMock()
    engine.translate = AsyncMock(side_effect=["Một hai ba.", "Bốn năm sáu."])
    article_id = uuid.uuid4()
    service = TranslationService(
        article_service, repository, engine, "model-id", chunk_word_limit=3
    )

    response = await service.translate_article(uuid.uuid4(), article_id)

    assert response.id == translation_id
    assert response.article_id == article_id
    assert response.translated_text_vi == "Một hai ba.\n\nBốn năm sáu."
    assert response.chunks_translated == 2
    assert [call.args[0] for call in engine.translate.await_args_list] == [
        "One two three.",
        "Four five six.",
    ]
    stored = repository.create.await_args.args[0]
    assert stored.user_id == repository.create.await_args.args[0].user_id
    assert stored.article_id == article_id
    assert stored.translated_text_vi == "Một hai ba.\n\nBốn năm sáu."
    assert stored.chunks_translated == 2


@pytest.mark.asyncio
async def test_translation_service_rejects_empty_article_content() -> None:
    article_service = MagicMock(spec=ArticleService)
    article_service.get_article = AsyncMock(return_value=SimpleNamespace(content_en="  "))
    repository = MagicMock(spec=TranslationRepository)
    engine = MagicMock()
    service = TranslationService(
        article_service, repository, engine, "model-id", chunk_word_limit=3
    )

    with pytest.raises(TranslationInputError, match="no translatable content"):
        await service.translate_article(uuid.uuid4(), uuid.uuid4())

    engine.translate.assert_not_called()


@pytest.mark.asyncio
async def test_translation_service_propagates_model_failures() -> None:
    article_service = MagicMock(spec=ArticleService)
    article_service.get_article = AsyncMock(return_value=SimpleNamespace(content_en="One two."))
    repository = MagicMock(spec=TranslationRepository)
    engine = MagicMock()
    engine.translate = AsyncMock(
        side_effect=TranslationModelUnavailableError(
            "The configured translation model is unavailable."
        )
    )
    service = TranslationService(
        article_service, repository, engine, "model-id", chunk_word_limit=3
    )

    with pytest.raises(TranslationModelUnavailableError):
        await service.translate_article(uuid.uuid4(), uuid.uuid4())


@pytest.mark.asyncio
async def test_translation_service_only_returns_a_translation_owned_by_requesting_user() -> None:
    article_service = MagicMock(spec=ArticleService)
    repository = MagicMock(spec=TranslationRepository)
    translation_id = uuid.uuid4()
    user_id = uuid.uuid4()
    repository.get_for_user = AsyncMock(
        return_value=SimpleNamespace(
            id=translation_id,
            article_id=uuid.uuid4(),
            article_title="Saved article",
            original_text_en="English source.",
            translated_text_vi="Bản dịch.",
            model_id="model-id",
            chunks_translated=1,
            created_at=datetime.now(UTC),
        )
    )
    service = TranslationService(article_service, repository, MagicMock(), "model-id", 100)

    response = await service.get_translation(user_id, translation_id)

    assert response.id == translation_id
    repository.get_for_user.assert_awaited_once_with(translation_id, user_id)


@pytest.mark.asyncio
async def test_translation_service_hides_translations_not_owned_by_requesting_user() -> None:
    repository = MagicMock(spec=TranslationRepository)
    repository.get_for_user = AsyncMock(return_value=None)
    service = TranslationService(
        MagicMock(spec=ArticleService), repository, MagicMock(), "model-id", 100
    )

    with pytest.raises(TranslationNotFoundError, match="Translation not found"):
        await service.get_translation(uuid.uuid4(), uuid.uuid4())


@pytest.mark.asyncio
async def test_translation_service_lists_only_the_current_user_history() -> None:
    repository = MagicMock(spec=TranslationRepository)
    user_id = uuid.uuid4()
    record = SimpleNamespace(
        id=uuid.uuid4(),
        article_id=uuid.uuid4(),
        article_title="I Am Handsome",
        translated_text_vi="Tôi đẹp trai.",
        model_id="demo-seed/manual-translation",
        created_at=datetime.now(UTC),
    )
    repository.list_for_user = AsyncMock(return_value=([record], 1))
    service = TranslationService(
        MagicMock(spec=ArticleService), repository, MagicMock(), "model-id", 100
    )

    response = await service.list_translations(user_id, TranslationListQuery(page=1, page_size=20))

    assert response.total_items == 1
    assert response.items[0].article_title == "I Am Handsome"
    repository.list_for_user.assert_awaited_once_with(user_id, offset=0, limit=20)
