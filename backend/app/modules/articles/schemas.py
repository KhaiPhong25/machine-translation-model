"""Query and response schemas for article browsing."""

import uuid
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ArticleSort(StrEnum):
    """Supported deterministic article-list orderings."""

    NEWEST = "newest"
    OLDEST = "oldest"
    TITLE_ASC = "title_asc"
    TITLE_DESC = "title_desc"
    RELEVANCE = "relevance"


class ArticleListQuery(BaseModel):
    """Validated filters, sorting, search, and pagination parameters."""

    q: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, min_length=1, max_length=120)
    source: str | None = Field(default=None, min_length=1, max_length=50)
    featured: bool | None = None
    published_from: date | None = None
    published_to: date | None = None
    sort: ArticleSort = ArticleSort.NEWEST
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

    @field_validator("q", "category", "source")
    @classmethod
    def strip_text_filters(cls, value: str | None) -> str | None:
        """Normalize surrounding whitespace and reject blank filters."""
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Filter value must not be blank")
        return cleaned

    @model_validator(mode="after")
    def validate_filter_combination(self) -> "ArticleListQuery":
        """Reject reversed date ranges and relevance sorting without search text."""
        if (
            self.published_from is not None
            and self.published_to is not None
            and self.published_from > self.published_to
        ):
            raise ValueError("published_from must not be after published_to")
        if self.sort == ArticleSort.RELEVANCE and self.q is None:
            raise ValueError("Relevance sorting requires q")
        return self


class CategorySummary(BaseModel):
    """Category information embedded in an article card."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str


class AuthorSummary(BaseModel):
    """Author information embedded in an article card."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    display_name: str
    orcid: str | None


class ArticleListItem(BaseModel):
    """Public article-card representation without the full article body."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    abstract_en: str | None
    category: CategorySummary | None
    authors: list[AuthorSummary]
    source_name: str | None
    source_url: str | None
    publication_date: date | None
    thumbnail_url: str | None
    is_featured: bool
    is_open_access: bool
    is_favorite: bool = False


class ArticleListResponse(BaseModel):
    """Paginated collection of public article cards."""

    items: list[ArticleListItem]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class ArticleDetailResponse(ArticleListItem):
    """Complete public representation of one published source article."""

    external_source: str
    external_id: str
    pmid: str | None
    pmcid: str | None
    doi: str | None
    content_en: str
    content_structure: list[dict[str, object]]
    language: str
    license: str | None
    content_hash: str
