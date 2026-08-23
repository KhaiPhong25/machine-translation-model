"""Unit tests for article-list business logic."""

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.modules.articles.exceptions import ArticleNotFoundError
from app.modules.articles.repository import ArticleRepository
from app.modules.articles.schemas import ArticleListQuery
from app.modules.articles.service import ArticleService


@pytest.mark.asyncio
async def test_article_service_maps_pagination_to_repository_criteria() -> None:
    repository = MagicMock(spec=ArticleRepository)
    repository.list_published = AsyncMock(return_value=([], 21))
    service = ArticleService(repository)

    response = await service.list_articles(
        ArticleListQuery(
            q="  heart disease  ",
            category="cardiology",
            page=2,
            page_size=10,
        )
    )

    criteria = repository.list_published.call_args.args[0]
    assert criteria.query == "heart disease"
    assert criteria.category_slug == "cardiology"
    assert criteria.offset == 10
    assert criteria.limit == 10
    assert response.total_items == 21
    assert response.total_pages == 3
    assert response.items == []


@pytest.mark.asyncio
async def test_article_service_raises_not_found_for_unpublished_or_missing_article() -> None:
    repository = MagicMock(spec=ArticleRepository)
    repository.get_published_by_id = AsyncMock(return_value=None)
    service = ArticleService(repository)
    article_id = uuid.uuid4()

    with pytest.raises(ArticleNotFoundError, match="Article not found"):
        await service.get_article(article_id)

    repository.get_published_by_id.assert_awaited_once_with(article_id)
