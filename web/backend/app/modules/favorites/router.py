"""Authenticated HTTP routes for saving and unsaving articles."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_database_session
from app.modules.articles.dependencies import get_article_service
from app.modules.articles.exceptions import ArticleNotFoundError
from app.modules.articles.service import ArticleService
from app.modules.auth.dependencies import get_authenticated_user
from app.modules.auth.models import User
from app.modules.favorites.repository import FavoriteRepository
from app.modules.favorites.schemas import (
    FavoriteListQuery,
    FavoriteListResponse,
    SaveArticleResponse,
)
from app.modules.favorites.service import FavoriteService

router = APIRouter(tags=["favorites"])


def get_favorite_service(
    session: Annotated[AsyncSession, Depends(get_database_session)],
    article_service: Annotated[ArticleService, Depends(get_article_service)],
) -> FavoriteService:
    """Create a favorites service using public module service boundaries."""
    return FavoriteService(FavoriteRepository(session), article_service)


@router.get("/favorites", response_model=FavoriteListResponse)
async def list_favorites(
    query: Annotated[FavoriteListQuery, Depends()],
    user: Annotated[User, Depends(get_authenticated_user)],
    service: Annotated[FavoriteService, Depends(get_favorite_service)],
) -> FavoriteListResponse:
    """List the authenticated user's saved article cards."""
    return await service.list_favorites(user.id, query)


@router.post("/articles/{article_id}/save", response_model=SaveArticleResponse)
async def save_article(
    article_id: uuid.UUID,
    user: Annotated[User, Depends(get_authenticated_user)],
    service: Annotated[FavoriteService, Depends(get_favorite_service)],
) -> SaveArticleResponse:
    """Save a published article for the authenticated user."""
    try:
        return await service.save(user.id, article_id)
    except ArticleNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.delete("/articles/{article_id}/save", status_code=status.HTTP_204_NO_CONTENT)
async def unsave_article(
    article_id: uuid.UUID,
    user: Annotated[User, Depends(get_authenticated_user)],
    service: Annotated[FavoriteService, Depends(get_favorite_service)],
) -> Response:
    """Remove a published article from the authenticated user's saved items."""
    try:
        await service.unsave(user.id, article_id)
    except ArticleNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
