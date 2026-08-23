"""Business logic for idempotently persisting sourced Open Access articles."""

import hashlib

from sqlalchemy.exc import IntegrityError

from app.modules.articles.europe_pmc_client import ImportedArticle
from app.modules.articles.models import Article, ArticleAuthor, Author, Category
from app.modules.articles.repository import ArticleRepository


class ArticleSeedService:
    """Persist externally sourced article records while preserving source identifiers."""

    def __init__(self, repository: ArticleRepository) -> None:
        self._repository = repository

    async def seed(
        self,
        imported_articles: list[ImportedArticle],
        external_source: str = "europe_pmc",
        is_open_access: bool = True,
    ) -> tuple[int, int]:
        """Insert new source articles and return created and skipped counts."""
        created = 0
        skipped = 0
        for imported in imported_articles:
            existing = await self._repository.get_article_by_external_id(
                external_source, imported.external_id
            )
            if existing is not None:
                skipped += 1
                continue
            category = await self._get_or_create_category(imported)
            authors: list[Author] = []
            seen_author_keys: set[tuple[str, str]] = set()
            for imported_author in imported.authors:
                author_key = self._author_key(imported_author.display_name, imported_author.orcid)
                if author_key in seen_author_keys:
                    continue
                seen_author_keys.add(author_key)
                author = await self._get_or_create_author(
                    imported_author.display_name, imported_author.orcid
                )
                authors.append(author)
            author_links = [
                ArticleAuthor(author=author, position=position)
                for position, author in enumerate(authors)
            ]
            article = Article(
                category=category,
                external_source=external_source,
                external_id=imported.external_id,
                pmid=imported.pmid,
                pmcid=imported.pmcid,
                doi=imported.doi,
                title=imported.title,
                abstract_en=imported.abstract_en,
                content_en=imported.content_en,
                source_name=imported.source_name,
                source_url=imported.source_url,
                license=imported.license,
                is_open_access=is_open_access,
                publication_date=imported.publication_date,
                status="published",
                content_hash=hashlib.sha256(imported.content_en.encode()).hexdigest(),
                source_metadata=imported.source_metadata,
                author_links=author_links,
            )
            self._repository.add_article(article)
            created += 1
        try:
            await self._repository.flush()
            await self._repository.commit()
        except IntegrityError:
            await self._repository.rollback()
            raise
        return created, skipped

    async def _get_or_create_category(self, imported: ImportedArticle) -> Category:
        category = await self._repository.get_category_by_slug(imported.category_slug)
        if category is None:
            category = Category(name=imported.category_name, slug=imported.category_slug)
            self._repository.add_category(category)
        return category

    async def _get_or_create_author(self, display_name: str, orcid: str | None) -> Author:
        author = await self._repository.get_author(display_name, orcid)
        if author is None:
            author = Author(display_name=display_name, orcid=orcid)
            self._repository.add_author(author)
        return author

    @staticmethod
    def _author_key(display_name: str, orcid: str | None) -> tuple[str, str]:
        """Build a stable per-article key for de-duplicating source authors."""
        if orcid is not None:
            return ("orcid", orcid.casefold())
        return ("name", display_name.casefold())
