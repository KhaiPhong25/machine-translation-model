"""Idempotent development seed for manually testing PDF export."""

import asyncio
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import async_session_factory
from app.modules.articles.europe_pmc_client import ImportedArticle, ImportedAuthor
from app.modules.articles.repository import ArticleRepository
from app.modules.articles.seed_service import ArticleSeedService
from app.modules.articles.service import ArticleService
from app.modules.auth.repository import AuthRepository
from app.modules.auth.security import PasswordManager, TokenManager
from app.modules.auth.seed import seed_auth_data
from app.modules.auth.service import AuthService
from app.modules.translations.models import Translation
from app.modules.translations.repository import TranslationRepository

DEMO_EMAIL = "user@example.com"
DEMO_EXTERNAL_SOURCE = "demo"
DEMO_EXTERNAL_ID = "i-am-handsome-pdf-v1"
DEMO_TITLE = "I Am Handsome"
DEMO_ORIGINAL = (
    "This demonstration article explains how positive self-image and healthy daily routines can "
    "support emotional wellbeing. It is sample content for testing the bilingual PDF export "
    "feature."
)
DEMO_TRANSLATION = (
    "Bài viết minh họa này giải thích cách hình ảnh tích cực về bản thân và các thói quen "
    "lành mạnh hằng ngày có thể hỗ trợ sức khỏe tinh thần. Đây là nội dung mẫu để kiểm thử "
    "tính năng xuất PDF song ngữ."
)


@dataclass(frozen=True)
class PdfDemoSeedResult:
    """Stable identifiers and creation state returned by the PDF demo seed."""

    article_id: str
    translation_id: str
    created: bool


class PdfDemoSeedService:
    """Create a published demo article and a saved translation for the demo user."""

    def __init__(
        self,
        article_seed_service: ArticleSeedService,
        article_service: ArticleService,
        auth_service: AuthService,
        translation_repository: TranslationRepository,
    ) -> None:
        self._article_seed_service = article_seed_service
        self._article_service = article_service
        self._auth_service = auth_service
        self._translation_repository = translation_repository

    async def seed(self) -> PdfDemoSeedResult:
        """Create the demo data once and return identifiers suitable for API testing."""
        await self._article_seed_service.seed(
            [self._demo_article()], external_source=DEMO_EXTERNAL_SOURCE, is_open_access=False
        )
        article = await self._article_service.get_published_by_external_id(
            DEMO_EXTERNAL_SOURCE, DEMO_EXTERNAL_ID
        )
        user = await self._auth_service.get_active_user_by_email(DEMO_EMAIL)
        if user is None:
            raise RuntimeError(f"The demo user {DEMO_EMAIL} was not created.")
        existing = await self._translation_repository.get_by_user_and_source(
            user.id, article.id, article.content_hash
        )
        if existing is not None:
            return PdfDemoSeedResult(str(article.id), str(existing.id), created=False)

        translation = await self._translation_repository.create(
            Translation(
                user_id=user.id,
                article_id=article.id,
                article_title=article.title,
                article_authors=", ".join(author.display_name for author in article.authors)
                or None,
                source_name=article.source_name,
                source_url=article.source_url,
                original_text_en=article.content_en,
                translated_text_vi=DEMO_TRANSLATION,
                model_id="demo-seed/manual-translation",
                chunks_translated=1,
                source_content_hash=article.content_hash,
            )
        )
        return PdfDemoSeedResult(str(article.id), str(translation.id), created=True)

    @staticmethod
    def _demo_article() -> ImportedArticle:
        """Build source data consistent with an ordinary browseable English article."""
        return ImportedArticle(
            category_name="Wellbeing",
            category_slug="wellbeing",
            external_id=DEMO_EXTERNAL_ID,
            pmid=None,
            pmcid="DEMO-I-AM-HANDSOME-PDF",
            doi=None,
            title=DEMO_TITLE,
            abstract_en="A short demo article for testing translated PDF download.",
            content_en=DEMO_ORIGINAL,
            authors=(ImportedAuthor(display_name="MediTranslate Demo", orcid=None),),
            source_name="MediTranslate Demo",
            source_url="https://example.test/demo/i-am-handsome",
            license="Demo content",
            publication_date=None,
            source_metadata={"provider": "MediTranslate demo", "is_open_access": False},
        )


async def seed_pdf_demo_data(session: AsyncSession) -> PdfDemoSeedResult:
    """Seed credentials, article, and saved translation in a caller-provided session."""
    await seed_auth_data(session)
    article_repository = ArticleRepository(session)
    return await PdfDemoSeedService(
        ArticleSeedService(article_repository),
        ArticleService(article_repository),
        AuthService(AuthRepository(session), PasswordManager(), TokenManager(get_settings())),
        TranslationRepository(session),
    ).seed()


async def run_seed() -> PdfDemoSeedResult:
    """Open a database session and seed the PDF export demo data."""
    async with async_session_factory() as session:
        return await seed_pdf_demo_data(session)


def main() -> None:
    """Run the PDF export demo seed and print a ready-to-use translation identifier."""
    result = asyncio.run(run_seed())
    state = "created" if result.created else "already exists"
    print(
        f"PDF demo seed {state}: article_id={result.article_id} "
        f"translation_id={result.translation_id} user={DEMO_EMAIL}"
    )


if __name__ == "__main__":
    main()
