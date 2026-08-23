"""Response schemas for saved article actions."""

import uuid

from pydantic import BaseModel, Field

from app.modules.articles.schemas import ArticleListItem


class SaveArticleResponse(BaseModel):
    """Current saved state for an article owned by the authenticated user."""

    article_id: uuid.UUID
    saved: bool


class FavoriteListQuery(BaseModel):
    """Validated pagination for the authenticated user's favorite articles."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class FavoriteListResponse(BaseModel):
    """Paginated favorite article cards for the current user only."""

    items: list[ArticleListItem]
    page: int
    page_size: int
    total_items: int
    total_pages: int
