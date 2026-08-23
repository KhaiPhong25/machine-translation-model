"""Business logic for saving and unsaving medical articles."""

import uuid

from sqlalchemy.exc import IntegrityError

from app.modules.articles.service import ArticleService
from app.modules.favorites.models import Favorite
from app.modules.favorites.repository import FavoriteRepository
from app.modules.favorites.schemas import (
    FavoriteListQuery,
    FavoriteListResponse,
    SaveArticleResponse,
)


class FavoriteService:
    """Manage idempotent user-owned saved article associations."""

    def __init__(self, repository: FavoriteRepository, article_service: ArticleService) -> None:
        self._repository = repository
        self._articles = article_service

    async def save(self, user_id: uuid.UUID, article_id: uuid.UUID) -> SaveArticleResponse:
        """Save a published article once for the authenticated user."""
        await self._articles.ensure_published(article_id)
        if await self._repository.get(user_id, article_id) is None:
            self._repository.add(Favorite(user_id=user_id, article_id=article_id))
            try:
                await self._repository.commit()
            except IntegrityError:
                await self._repository.rollback()
        return SaveArticleResponse(article_id=article_id, saved=True)

    async def list_favorites(
        self, user_id: uuid.UUID, query: FavoriteListQuery
    ) -> FavoriteListResponse:
        """Return a paginated collection of the current user's saved article cards."""
        article_ids, total = await self._repository.list_article_ids(
            user_id, offset=(query.page - 1) * query.page_size, limit=query.page_size
        )
        return FavoriteListResponse(
            items=await self._articles.list_published_by_ids(article_ids),
            page=query.page,
            page_size=query.page_size,
            total_items=total,
            total_pages=(total + query.page_size - 1) // query.page_size,
        )

    async def get_saved_article_ids(
        self, user_id: uuid.UUID, article_ids: list[uuid.UUID]
    ) -> set[uuid.UUID]:
        """Return saved identifiers from an article page for the current user."""
        return await self._repository.get_saved_article_ids(user_id, article_ids)

    async def unsave(self, user_id: uuid.UUID, article_id: uuid.UUID) -> None:
        """Idempotently remove the user's saved association for a published article."""
        await self._articles.ensure_published(article_id)
        await self._repository.delete(user_id, article_id)
        await self._repository.commit()
