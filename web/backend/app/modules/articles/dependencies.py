"""Reusable FastAPI dependencies supplied by the article module."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_database_session
from app.modules.articles.repository import ArticleRepository
from app.modules.articles.service import ArticleService


def get_article_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
) -> ArticleService:
    """Create an article service for the current request."""
    return ArticleService(ArticleRepository(session))
