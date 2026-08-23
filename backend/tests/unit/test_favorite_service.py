"""Unit tests for saved article business logic."""

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.modules.articles.service import ArticleService
from app.modules.favorites.models import Favorite
from app.modules.favorites.repository import FavoriteRepository
from app.modules.favorites.schemas import FavoriteListQuery
from app.modules.favorites.service import FavoriteService


def build_service() -> tuple[FavoriteService, FavoriteRepository, ArticleService]:
    """Build a favorite service with isolated dependencies."""
    repository = MagicMock(spec=FavoriteRepository)
    article_service = MagicMock(spec=ArticleService)
    article_service.ensure_published = AsyncMock()
    return FavoriteService(repository, article_service), repository, article_service


@pytest.mark.asyncio
async def test_save_creates_association_only_when_missing() -> None:
    service, repository, article_service = build_service()
    repository.get = AsyncMock(return_value=None)
    repository.commit = AsyncMock()
    user_id = uuid.uuid4()
    article_id = uuid.uuid4()

    response = await service.save(user_id, article_id)

    article_service.ensure_published.assert_awaited_once_with(article_id)
    favorite: Favorite = repository.add.call_args.args[0]
    assert favorite.user_id == user_id
    assert favorite.article_id == article_id
    repository.commit.assert_awaited_once()
    assert response.saved is True


@pytest.mark.asyncio
async def test_duplicate_save_is_idempotent() -> None:
    service, repository, _ = build_service()
    repository.get = AsyncMock(return_value=Favorite())
    user_id = uuid.uuid4()
    article_id = uuid.uuid4()

    response = await service.save(user_id, article_id)

    repository.add.assert_not_called()
    repository.commit.assert_not_called()
    assert response.article_id == article_id


@pytest.mark.asyncio
async def test_unsave_is_scoped_to_user_and_idempotent() -> None:
    service, repository, article_service = build_service()
    repository.delete = AsyncMock()
    repository.commit = AsyncMock()
    user_id = uuid.uuid4()
    article_id = uuid.uuid4()

    await service.unsave(user_id, article_id)

    article_service.ensure_published.assert_awaited_once_with(article_id)
    repository.delete.assert_awaited_once_with(user_id, article_id)
    repository.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_list_favorites_uses_the_current_users_article_identifiers() -> None:
    service, repository, article_service = build_service()
    user_id = uuid.uuid4()
    article_ids = [uuid.uuid4(), uuid.uuid4()]
    repository.list_article_ids = AsyncMock(return_value=(article_ids, 2))
    article_service.list_published_by_ids = AsyncMock(return_value=[])

    response = await service.list_favorites(user_id, FavoriteListQuery(page=2, page_size=1))

    repository.list_article_ids.assert_awaited_once_with(user_id, offset=1, limit=1)
    article_service.list_published_by_ids.assert_awaited_once_with(article_ids)
    assert response.page == 2
    assert response.page_size == 1
    assert response.total_items == 2
    assert response.total_pages == 2
