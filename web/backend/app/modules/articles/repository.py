"""Database queries for public medical article browsing."""

import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, literal, literal_column, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.elements import ColumnElement

from app.modules.articles.models import Article, ArticleAuthor, Author, Category
from app.modules.articles.schemas import ArticleSort


@dataclass(frozen=True)
class ArticleListCriteria:
    """Repository-ready article search and pagination criteria."""

    query: str | None
    category_slug: str | None
    source: str | None
    featured: bool | None
    published_from: date | None
    published_to: date | None
    sort: ArticleSort
    offset: int
    limit: int


def article_search_document() -> ColumnElement[str]:
    """Build the indexed English PostgreSQL search document expression."""
    combined = (
        func.coalesce(Article.title, "")
        + literal(" ")
        + func.coalesce(Article.abstract_en, "")
        + literal(" ")
        + func.coalesce(Article.content_en, "")
    )
    return func.to_tsvector(literal_column("'english'::regconfig"), combined)


def postgres_search_query(query: str) -> ColumnElement[object]:
    """Build a safe web-style PostgreSQL full-text query expression."""
    return func.websearch_to_tsquery(literal_column("'english'::regconfig"), query)


class ArticleRepository:
    """Read published articles using database-native filtering and search."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_category_by_slug(self, slug: str) -> Category | None:
        """Return a category by its normalized slug."""
        statement = select(Category).where(Category.slug == slug)
        return (await self._session.scalars(statement)).one_or_none()

    async def get_article_by_external_id(
        self, external_source: str, external_id: str
    ) -> Article | None:
        """Return an imported article by its source-stable external identifier."""
        statement = select(Article).where(
            Article.external_source == external_source,
            Article.external_id == external_id,
        )
        return (await self._session.scalars(statement)).one_or_none()

    async def get_published_by_external_id(
        self, external_source: str, external_id: str
    ) -> Article | None:
        """Return one published source article and its display relationships."""
        statement = (
            select(Article)
            .where(
                Article.external_source == external_source,
                Article.external_id == external_id,
                Article.status == "published",
            )
            .options(
                selectinload(Article.category),
                selectinload(Article.author_links).selectinload(ArticleAuthor.author),
            )
        )
        return (await self._session.scalars(statement)).one_or_none()

    async def get_author(self, display_name: str, orcid: str | None) -> Author | None:
        """Return an author by ORCID when available, otherwise by display name."""
        if orcid is not None:
            statement = select(Author).where(Author.orcid == orcid)
        else:
            statement = select(Author).where(Author.display_name == display_name)
        return (await self._session.scalars(statement)).first()

    def add_category(self, category: Category) -> None:
        """Stage a source category for persistence."""
        self._session.add(category)

    def add_author(self, author: Author) -> None:
        """Stage a source author for persistence."""
        self._session.add(author)

    def add_article(self, article: Article) -> None:
        """Stage an imported article for persistence."""
        self._session.add(article)

    async def flush(self) -> None:
        """Flush staged seed data so constraints are checked before commit."""
        await self._session.flush()

    async def commit(self) -> None:
        """Commit the current article transaction."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Roll back the current article transaction."""
        await self._session.rollback()

    async def get_published_by_id(self, article_id: uuid.UUID) -> Article | None:
        """Return a published article with display relationships by identifier."""
        statement = (
            select(Article)
            .where(Article.id == article_id, Article.status == "published")
            .options(
                selectinload(Article.category),
                selectinload(Article.author_links).selectinload(ArticleAuthor.author),
            )
        )
        return (await self._session.scalars(statement)).one_or_none()

    async def list_published_by_ids(self, article_ids: list[uuid.UUID]) -> list[Article]:
        """Return published article entities for the supplied identifiers."""
        if not article_ids:
            return []
        statement = (
            select(Article)
            .where(Article.id.in_(article_ids), Article.status == "published")
            .options(
                selectinload(Article.category),
                selectinload(Article.author_links).selectinload(ArticleAuthor.author),
            )
        )
        return list((await self._session.scalars(statement)).all())

    async def list_published(self, criteria: ArticleListCriteria) -> tuple[list[Article], int]:
        """Return one article page and the total number of matching records."""
        filters: list[ColumnElement[bool]] = [Article.status == "published"]
        if criteria.category_slug is not None:
            filters.append(Article.category.has(Category.slug == criteria.category_slug.casefold()))
        if criteria.source is not None:
            filters.append(func.lower(Article.external_source) == criteria.source.casefold())
        if criteria.featured is not None:
            filters.append(Article.is_featured.is_(criteria.featured))
        if criteria.published_from is not None:
            filters.append(Article.publication_date >= criteria.published_from)
        if criteria.published_to is not None:
            filters.append(Article.publication_date <= criteria.published_to)

        rank: ColumnElement[float] | None = None
        if criteria.query is not None:
            search_filter, rank = self._search_filter(criteria.query)
            filters.append(search_filter)

        count_statement = select(func.count(Article.id)).where(*filters)
        total = int((await self._session.scalar(count_statement)) or 0)

        statement = (
            select(Article)
            .where(*filters)
            .options(
                selectinload(Article.category),
                selectinload(Article.author_links).selectinload(ArticleAuthor.author),
            )
            .order_by(*self._order_by(criteria.sort, rank))
            .offset(criteria.offset)
            .limit(criteria.limit)
        )
        articles = list((await self._session.scalars(statement)).all())
        return articles, total

    def _search_filter(self, query: str) -> tuple[ColumnElement[bool], ColumnElement[float]]:
        if self._session.bind is not None and self._session.bind.dialect.name == "postgresql":
            document = article_search_document()
            tsquery = postgres_search_query(query)
            predicate = document.bool_op("@@")(tsquery)
            author_match = Article.author_links.any(
                ArticleAuthor.author.has(Author.display_name.ilike(f"%{query}%"))
            )
            return or_(predicate, author_match), func.ts_rank_cd(document, tsquery)

        pattern = f"%{query.casefold()}%"
        combined = (
            func.coalesce(Article.title, "")
            + literal(" ")
            + func.coalesce(Article.abstract_en, "")
            + literal(" ")
            + func.coalesce(Article.content_en, "")
        )
        predicate = or_(
            func.lower(combined).like(pattern),
            Article.author_links.any(
                ArticleAuthor.author.has(func.lower(Author.display_name).like(pattern))
            ),
        )
        return predicate, literal(0.0)

    @staticmethod
    def _order_by(
        sort: ArticleSort, rank: ColumnElement[float] | None
    ) -> tuple[ColumnElement[object], ...]:
        if sort == ArticleSort.OLDEST:
            return (Article.publication_date.asc().nulls_last(), Article.id.asc())
        if sort == ArticleSort.TITLE_ASC:
            return (func.lower(Article.title).asc(), Article.id.asc())
        if sort == ArticleSort.TITLE_DESC:
            return (func.lower(Article.title).desc(), Article.id.asc())
        if sort == ArticleSort.RELEVANCE and rank is not None:
            return (
                rank.desc(),
                Article.publication_date.desc().nulls_last(),
                Article.id.asc(),
            )
        return (
            Article.publication_date.desc().nulls_last(),
            Article.created_at.desc(),
            Article.id.asc(),
        )
