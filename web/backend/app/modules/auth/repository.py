"""Database access for users and refresh-token sessions."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import RefreshToken, User


class AuthRepository:
    """Persist authentication state without containing business decisions."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_user_by_email(self, email: str) -> User | None:
        """Find a user by normalized email."""
        result = await self._session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: uuid.UUID) -> User | None:
        """Find a user by identifier."""
        return await self._session.get(User, user_id)

    def add_user(self, user: User) -> None:
        """Stage a user for persistence."""
        self._session.add(user)

    def add_refresh_token(self, token: RefreshToken) -> None:
        """Stage a refresh-token record for persistence."""
        self._session.add(token)

    async def get_refresh_token_for_update(self, jti_hash: str) -> RefreshToken | None:
        """Lock and return a refresh token when supported by the database."""
        result = await self._session.execute(
            select(RefreshToken).where(RefreshToken.jti_hash == jti_hash).with_for_update()
        )
        return result.scalar_one_or_none()

    async def revoke_family(self, family_id: uuid.UUID) -> None:
        """Revoke every active refresh token in a compromised token family."""
        await self._session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )

    async def flush(self) -> None:
        """Flush staged changes so constraints are checked."""
        await self._session.flush()

    async def commit(self) -> None:
        """Commit the current authentication transaction."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Roll back the current authentication transaction."""
        await self._session.rollback()

    async def refresh_user(self, user: User) -> None:
        """Reload generated user values after persistence."""
        await self._session.refresh(user)
