"""Command-line entry point for Europe PMC Open Access article seed data."""

import asyncio

import httpx

from app.core.database import async_session_factory
from app.modules.articles.europe_pmc_client import EuropePmcClient
from app.modules.articles.repository import ArticleRepository
from app.modules.articles.seed_service import ArticleSeedService


async def run_seed(target_count: int = 15) -> tuple[int, int, int]:
    """Fetch and persist balanced Open Access articles in three token-length buckets."""
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        imported_articles = await EuropePmcClient(client).fetch_token_bucketed_articles(
            target_count
        )
    async with async_session_factory() as session:
        created, skipped = await ArticleSeedService(ArticleRepository(session)).seed(
            imported_articles
        )
    return len(imported_articles), created, skipped


def main() -> None:
    """Seed Open Access articles and report the persisted result."""
    fetched, created, skipped = asyncio.run(run_seed())
    print(
        "Open Access article seed complete: "
        f"fetched={fetched}, created={created}, skipped={skipped}"
    )


if __name__ == "__main__":
    main()
