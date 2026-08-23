"""Integration tests for the PDF-export demo seed flow."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.models import Base
from app.modules.articles.models import Article
from app.modules.translations.demo_seed import DEMO_TITLE, seed_pdf_demo_data
from app.modules.translations.models import Translation


@pytest.fixture
async def demo_seed_session() -> AsyncIterator[AsyncSession]:
    """Provide a database containing every model used by the demo seed."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest.mark.asyncio
async def test_pdf_demo_seed_creates_and_reuses_saved_translation(
    demo_seed_session: AsyncSession,
) -> None:
    """Create the requested article and preserve one exportable translation snapshot."""
    first = await seed_pdf_demo_data(demo_seed_session)
    second = await seed_pdf_demo_data(demo_seed_session)
    article = (await demo_seed_session.scalars(select(Article))).one()
    translation = (await demo_seed_session.scalars(select(Translation))).one()

    assert first.created is True
    assert second.created is False
    assert first.translation_id == second.translation_id
    assert article.title == DEMO_TITLE
    assert translation.article_id == article.id
    assert "Bài viết minh họa" in translation.translated_text_vi
