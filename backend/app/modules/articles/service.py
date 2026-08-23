"""Business logic for public medical article browsing."""

import uuid

from app.modules.articles.exceptions import ArticleNotFoundError
from app.modules.articles.models import Article
from app.modules.articles.repository import ArticleListCriteria, ArticleRepository
from app.modules.articles.schemas import (
    ArticleDetailResponse,
    ArticleListItem,
    ArticleListQuery,
    ArticleListResponse,
)


class ArticleService:
    """Expose safe, paginated access to published source articles."""

    def __init__(self, repository: ArticleRepository) -> None:
        self._repository = repository

    async def get_article(self, article_id: uuid.UUID) -> ArticleDetailResponse:
        """Return the complete public representation of a published article."""
        article = await self._get_published_entity(article_id)
        return ArticleDetailResponse.model_validate(article)

    async def ensure_published(self, article_id: uuid.UUID) -> None:
        """Ensure an article is available without exposing its repository to other modules."""
        await self._get_published_entity(article_id)

    async def get_published_by_external_id(
        self, external_source: str, external_id: str
    ) -> ArticleDetailResponse:
        """Return a published source article using its stable source identity."""
        article = await self._repository.get_published_by_external_id(external_source, external_id)
        if article is None:
            raise ArticleNotFoundError("Article not found")
        return ArticleDetailResponse.model_validate(article)

    async def list_published_by_ids(self, article_ids: list[uuid.UUID]) -> list[ArticleListItem]:
        """Return published article cards while preserving the requested identifier order."""
        articles = await self._repository.list_published_by_ids(article_ids)
        cards_by_id = {article.id: ArticleListItem.model_validate(article) for article in articles}
        return [cards_by_id[article_id] for article_id in article_ids if article_id in cards_by_id]

    async def list_articles(
        self, query: ArticleListQuery, favorite_article_ids: set[uuid.UUID] | None = None
    ) -> ArticleListResponse:
        """Return a validated page of published articles."""
        articles, total = await self._repository.list_published(
            ArticleListCriteria(
                query=query.q,
                category_slug=query.category,
                source=query.source,
                featured=query.featured,
                published_from=query.published_from,
                published_to=query.published_to,
                sort=query.sort,
                offset=(query.page - 1) * query.page_size,
                limit=query.page_size,
            )
        )
        return ArticleListResponse(
            items=[
                ArticleListItem.model_validate(article).model_copy(
                    update={"is_favorite": article.id in (favorite_article_ids or set())}
                )
                for article in articles
            ],
            page=query.page,
            page_size=query.page_size,
            total_items=total,
            total_pages=(total + query.page_size - 1) // query.page_size,
        )

    @staticmethod
    def mark_favorites(
        response: ArticleListResponse, favorite_article_ids: set[uuid.UUID]
    ) -> ArticleListResponse:
        """Annotate an existing article page without issuing another article query."""
        return response.model_copy(
            update={
                "items": [
                    item.model_copy(update={"is_favorite": item.id in favorite_article_ids})
                    for item in response.items
                ]
            }
        )

    async def _get_published_entity(self, article_id: uuid.UUID) -> Article:
        article = await self._repository.get_published_by_id(article_id)
        if article is None:
            raise ArticleNotFoundError("Article not found")
        return article
