"""Business logic for translating published articles."""

import re
import uuid
from collections.abc import Sequence
from typing import Protocol

from app.modules.articles.service import ArticleService
from app.modules.translations.exceptions import TranslationInputError, TranslationNotFoundError
from app.modules.translations.models import Translation
from app.modules.translations.repository import TranslationRepository
from app.modules.translations.schemas import (
    TextTranslationResponse,
    TranslationListItem,
    TranslationListQuery,
    TranslationListResponse,
    TranslationResponse,
)


class TranslationEngine(Protocol):
    """Contract implemented by a model-backed translator."""

    async def translate(self, text: str) -> str:
        """Translate one English source chunk into Vietnamese."""


class TranslationService:
    """Translate published articles while preserving source order across long inputs."""

    def __init__(
        self,
        article_service: ArticleService,
        repository: TranslationRepository,
        engine: TranslationEngine,
        model_id: str,
        chunk_word_limit: int,
    ) -> None:
        """Initialize translation dependencies.

        Args:
            article_service: Public article-service interface used to retrieve source text.
            repository: Translation storage scoped to this module.
            engine: Model-backed translator for individual chunks.
            model_id: Identifier reported to API consumers for traceability.
            chunk_word_limit: Maximum source words supplied to each model invocation.
        """
        self._article_service = article_service
        self._repository = repository
        self._engine = engine
        self._model_id = model_id
        self._chunk_word_limit = chunk_word_limit

    async def translate_text(self, text: str) -> TextTranslationResponse:
        """Translate user-provided English text without creating article history."""
        chunks = split_source_text(text, self._chunk_word_limit)
        if not chunks:
            raise TranslationInputError("Enter English text to translate.")
        translated_chunks = [await self._engine.translate(chunk) for chunk in chunks]
        return TextTranslationResponse(
            original_text_en=text.strip(),
            translated_text_vi="\n\n".join(translated_chunks),
            model_id=self._model_id,
            chunks_translated=len(chunks),
        )

    async def translate_article(
        self, user_id: uuid.UUID, article_id: uuid.UUID
    ) -> TranslationResponse:
        """Translate a published article into Vietnamese.

        Args:
            user_id: Authenticated user who owns the saved translation.
            article_id: Identifier of the published English article.

        Returns:
            The complete Vietnamese translation with model metadata.

        Raises:
            TranslationInputError: If the article has no translatable source content.
            ArticleNotFoundError: If the article is unavailable through the article service.
            TranslationModelUnavailableError: If model generation fails.
        """
        article = await self._article_service.get_article(article_id)
        chunks = split_source_text(article.content_en, self._chunk_word_limit)
        if not chunks:
            raise TranslationInputError("The article has no translatable content.")
        translated_chunks = [await self._engine.translate(chunk) for chunk in chunks]
        stored = await self._repository.create(
            Translation(
                user_id=user_id,
                article_id=article_id,
                article_title=article.title,
                article_authors=(
                    ", ".join(author.display_name for author in article.authors) or None
                ),
                source_name=article.source_name,
                source_url=article.source_url,
                original_text_en=article.content_en,
                translated_text_vi="\n\n".join(translated_chunks),
                model_id=self._model_id,
                chunks_translated=len(chunks),
                source_content_hash=article.content_hash,
            )
        )
        return TranslationResponse(
            id=stored.id,
            article_id=article_id,
            article_title=stored.article_title,
            original_text_en=stored.original_text_en,
            translated_text_vi=stored.translated_text_vi,
            model_id=stored.model_id,
            chunks_translated=len(chunks),
            created_at=stored.created_at,
        )

    async def get_translation(
        self, user_id: uuid.UUID, translation_id: uuid.UUID
    ) -> TranslationResponse:
        """Return a saved translation only for its owner."""
        stored = await self._repository.get_for_user(translation_id, user_id)
        if stored is None:
            raise TranslationNotFoundError("Translation not found")
        return TranslationResponse(
            id=stored.id,
            article_id=stored.article_id,
            article_title=stored.article_title,
            original_text_en=stored.original_text_en,
            translated_text_vi=stored.translated_text_vi,
            model_id=stored.model_id,
            chunks_translated=stored.chunks_translated,
            created_at=stored.created_at,
        )

    async def list_translations(
        self, user_id: uuid.UUID, query: TranslationListQuery
    ) -> TranslationListResponse:
        """Return a paginated history containing only the requesting user's translations."""
        records, total = await self._repository.list_for_user(
            user_id, offset=(query.page - 1) * query.page_size, limit=query.page_size
        )
        return TranslationListResponse(
            items=[
                TranslationListItem(
                    id=record.id,
                    article_id=record.article_id,
                    article_title=record.article_title,
                    translated_text_vi=record.translated_text_vi,
                    model_id=record.model_id,
                    created_at=record.created_at,
                )
                for record in records
            ],
            page=query.page,
            page_size=query.page_size,
            total_items=total,
            total_pages=(total + query.page_size - 1) // query.page_size,
        )


def split_source_text(text: str, chunk_word_limit: int) -> Sequence[str]:
    """Split source text into ordered chunks of at most three sentences and a word limit.

    Args:
        text: Raw English article content.
        chunk_word_limit: Maximum number of whitespace-delimited words per chunk.

    Returns:
        Ordered, non-empty chunks that retain all source words.
    """
    normalized = text.strip()
    if not normalized:
        return []
    sentences = re.split(r"(?<=[.!?])\s+|\n+", normalized)
    chunks: list[str] = []
    current_words: list[str] = []
    current_sentence_count = 0
    for sentence in sentences:
        words = sentence.split()
        if current_sentence_count == 3 and current_words:
            chunks.append(" ".join(current_words))
            current_words = []
            current_sentence_count = 0
        sentence_started = False
        while words:
            available = chunk_word_limit - len(current_words)
            if available == 0:
                chunks.append(" ".join(current_words))
                current_words = []
                current_sentence_count = 0
                available = chunk_word_limit
            current_words.extend(words[:available])
            words = words[available:]
            sentence_started = True
            if len(current_words) == chunk_word_limit:
                chunks.append(" ".join(current_words))
                current_words = []
                current_sentence_count = 0
        if sentence_started and current_words:
            current_sentence_count += 1
    if current_words:
        chunks.append(" ".join(current_words))
    return chunks
