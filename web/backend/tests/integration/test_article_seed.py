"""Integration tests for persisting sourced Open Access article seed data."""

from collections.abc import AsyncIterator
from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.models import Base
from app.modules.articles.europe_pmc_client import ImportedArticle, ImportedAuthor
from app.modules.articles.models import Article, ArticleAuthor, Author, Category
from app.modules.articles.repository import ArticleRepository
from app.modules.articles.seed_service import ArticleSeedService


@pytest.fixture
async def seed_database_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Provide an isolated database for sourced article persistence tests."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    await engine.dispose()


def imported_article() -> ImportedArticle:
    """Build one valid Europe PMC record for integration testing."""
    return ImportedArticle(
        category_name="Cardiovascular Health",
        category_slug="cardiovascular-health",
        external_id="PMC123456",
        pmid="123456",
        pmcid="PMC123456",
        doi="10.1000/example",
        title="Heart Health Study",
        abstract_en="A clinical abstract.",
        content_en="Full Open Access medical article content.",
        authors=(ImportedAuthor(display_name="Jane Researcher", orcid="0000-0001"),),
        source_name="Medical Journal",
        source_url="https://europepmc.org/articles/PMC123456",
        license="cc by",
        publication_date=date(2024, 1, 15),
        source_metadata={"provider": "Europe PMC", "is_open_access": True},
    )


@pytest.mark.asyncio
async def test_article_seed_ignores_repeated_source_author(
    seed_database_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Avoid duplicate composite-key links when the source repeats an author."""
    article = imported_article()
    duplicated_author = ImportedAuthor(display_name="Jane Researcher", orcid="0000-0001")
    article_with_duplicate_author = ImportedArticle(
        **{**article.__dict__, "authors": (article.authors[0], duplicated_author)}
    )

    async with seed_database_factory() as session:
        result = await ArticleSeedService(ArticleRepository(session)).seed(
            [article_with_duplicate_author]
        )
        links = list((await session.scalars(select(ArticleAuthor))).all())

    assert result == (1, 0)
    assert len(links) == 1
    assert links[0].position == 0


@pytest.mark.asyncio
async def test_article_seed_persists_source_data_and_is_idempotent(
    seed_database_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with seed_database_factory() as session:
        service = ArticleSeedService(ArticleRepository(session))
        first = await service.seed([imported_article()])
    async with seed_database_factory() as session:
        service = ArticleSeedService(ArticleRepository(session))
        second = await service.seed([imported_article()])
        article = (await session.execute(select(Article))).scalar_one()
        category_count = await session.scalar(select(func.count()).select_from(Category))
        author_count = await session.scalar(select(func.count()).select_from(Author))
        link_count = await session.scalar(select(func.count()).select_from(ArticleAuthor))

    assert first == (1, 0)
    assert second == (0, 1)
    assert article.status == "published"
    assert article.is_open_access is True
    assert article.content_hash
    assert article.source_url == "https://europepmc.org/articles/PMC123456"
    assert category_count == 1
    assert author_count == 1
    assert link_count == 1
