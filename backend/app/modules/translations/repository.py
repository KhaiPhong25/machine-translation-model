"""Database access for user-owned translation records."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.translations.models import Translation


class TranslationRepository:
    """Persist and retrieve translations without accessing other module tables."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, translation: Translation) -> Translation:
        """Store a completed translation and return its persisted entity."""
        self._session.add(translation)
        await self._session.commit()
        await self._session.refresh(translation)
        return translation

    async def get_for_user(
        self, translation_id: uuid.UUID, user_id: uuid.UUID
    ) -> Translation | None:
        """Return one translation only when it belongs to the requesting user."""
        return await self._session.scalar(
            select(Translation).where(
                Translation.id == translation_id,
                Translation.user_id == user_id,
            )
        )

    async def get_by_user_and_source(
        self, user_id: uuid.UUID, article_id: uuid.UUID, source_content_hash: str
    ) -> Translation | None:
        """Return a previously seeded translation for the same user and source snapshot."""
        return await self._session.scalar(
            select(Translation).where(
                Translation.user_id == user_id,
                Translation.article_id == article_id,
                Translation.source_content_hash == source_content_hash,
            )
        )

    async def list_for_user(
        self, user_id: uuid.UUID, offset: int, limit: int
    ) -> tuple[list[Translation], int]:
        """Return a newest-first page of translations and its owner-scoped total."""
        filters = (Translation.user_id == user_id,)
        total = int(
            (await self._session.scalar(select(func.count(Translation.id)).where(*filters))) or 0
        )
        records = list(
            (
                await self._session.scalars(
                    select(Translation)
                    .where(*filters)
                    .order_by(Translation.created_at.desc(), Translation.id.desc())
                    .offset(offset)
                    .limit(limit)
                )
            ).all()
        )
        return records, total
