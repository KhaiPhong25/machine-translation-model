"""Database access for user-owned saved articles."""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.favorites.models import Favorite


class FavoriteRepository:
    """Persist favorites scoped by both user and article identifiers."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: uuid.UUID, article_id: uuid.UUID) -> Favorite | None:
        """Return a saved association owned by a specific user."""
        statement = select(Favorite).where(
            Favorite.user_id == user_id, Favorite.article_id == article_id
        )
        return (await self._session.scalars(statement)).one_or_none()

    async def list_article_ids(
        self, user_id: uuid.UUID, *, offset: int, limit: int
    ) -> tuple[list[uuid.UUID], int]:
        """Return one stable page of article identifiers saved by a specific user."""
        filters = (Favorite.user_id == user_id,)
        total = int(
            (await self._session.scalar(select(func.count(Favorite.id)).where(*filters))) or 0
        )
        statement = (
            select(Favorite.article_id)
            .where(*filters)
            .order_by(Favorite.created_at.desc(), Favorite.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return list((await self._session.scalars(statement)).all()), total

    async def get_saved_article_ids(
        self, user_id: uuid.UUID, article_ids: list[uuid.UUID]
    ) -> set[uuid.UUID]:
        """Return supplied identifiers saved by the given user."""
        if not article_ids:
            return set()
        statement = select(Favorite.article_id).where(
            Favorite.user_id == user_id, Favorite.article_id.in_(article_ids)
        )
        return set((await self._session.scalars(statement)).all())

    def add(self, favorite: Favorite) -> None:
        """Stage a new saved article association."""
        self._session.add(favorite)

    async def delete(self, user_id: uuid.UUID, article_id: uuid.UUID) -> None:
        """Delete only the matching user's saved article association."""
        await self._session.execute(
            delete(Favorite).where(Favorite.user_id == user_id, Favorite.article_id == article_id)
        )

    async def commit(self) -> None:
        """Commit the current favorites transaction."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Roll back the current favorites transaction."""
        await self._session.rollback()
