"""FastAPI dependencies supplied by the translation module."""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_database_session
from app.modules.articles.dependencies import get_article_service
from app.modules.articles.service import ArticleService
from app.modules.translations.engine import HuggingFaceEndpointTranslationEngine
from app.modules.translations.pdf_renderer import TranslationPdfRenderer
from app.modules.translations.repository import TranslationRepository
from app.modules.translations.service import TranslationService


@lru_cache
def get_translation_engine() -> HuggingFaceEndpointTranslationEngine:
    """Return the process-wide remote Hugging Face endpoint client."""
    return HuggingFaceEndpointTranslationEngine(get_settings())


def get_translation_service(
    article_service: Annotated[ArticleService, Depends(get_article_service)],
    session: Annotated[AsyncSession, Depends(get_database_session)],
    engine: Annotated[HuggingFaceEndpointTranslationEngine, Depends(get_translation_engine)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TranslationService:
    """Create the service that coordinates articles and model inference."""
    return TranslationService(
        article_service=article_service,
        repository=TranslationRepository(session),
        engine=engine,
        model_id=settings.translation_model_id,
        chunk_word_limit=settings.translation_chunk_word_limit,
    )


def get_translation_pdf_renderer() -> TranslationPdfRenderer:
    """Create the PDF renderer for a translation download request."""
    return TranslationPdfRenderer()
