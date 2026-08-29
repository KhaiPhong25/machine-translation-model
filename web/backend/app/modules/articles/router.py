"""Public HTTP routes for browsing medical articles."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.modules.articles.dependencies import get_article_service
from app.modules.articles.exceptions import ArticleNotFoundError
from app.modules.articles.schemas import (
    ArticleDetailResponse,
    ArticleListQuery,
    ArticleListResponse,
)
from app.modules.articles.service import ArticleService
from app.modules.auth.dependencies import get_optional_authenticated_user
from app.modules.auth.models import User
from app.modules.favorites.router import get_favorite_service
from app.modules.favorites.service import FavoriteService

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("", response_model=ArticleListResponse)
async def list_articles(
    query: Annotated[ArticleListQuery, Query()],
    service: Annotated[ArticleService, Depends(get_article_service)],
    user: Annotated[User | None, Depends(get_optional_authenticated_user)],
    favorite_service: Annotated[FavoriteService, Depends(get_favorite_service)],
) -> ArticleListResponse:
    """List published articles using filters, full-text search, sorting, and pagination."""
    response = await service.list_articles(query)
    if user is None:
        return response
    saved_ids = await favorite_service.get_saved_article_ids(
        user.id, [item.id for item in response.items]
    )
    return service.mark_favorites(response, saved_ids)


@router.get("/{article_id}", response_model=ArticleDetailResponse)
async def get_article(
    article_id: uuid.UUID,
    service: Annotated[ArticleService, Depends(get_article_service)],
) -> ArticleDetailResponse:
    """Return full content and metadata for one published article."""
    try:
        return await service.get_article(article_id)
    except ArticleNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
