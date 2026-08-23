"""Development seed-data business logic for the authentication module."""

from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError

from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.security import PasswordManager


@dataclass(frozen=True)
class SeedUserSpec:
    """Stable attributes for one seeded development account."""

    name: str
    email: str
    role: str


@dataclass(frozen=True)
class SeedResult:
    """Number of records created and updated by a seed run."""

    created: int
    updated: int


class AuthSeedService:
    """Idempotently create or refresh development-only user accounts."""

    def __init__(self, repository: AuthRepository, password_manager: PasswordManager) -> None:
        self._repository = repository
        self._passwords = password_manager

    async def seed_users(self, specs: tuple[SeedUserSpec, ...], password: str) -> SeedResult:
        """Upsert seed users and ensure they share the requested demo password."""
        created = 0
        updated = 0
        for spec in specs:
            normalized_email = spec.email.strip().casefold()
            user = await self._repository.get_user_by_email(normalized_email)
            if user is None:
                self._repository.add_user(
                    User(
                        name=spec.name,
                        email=normalized_email,
                        password_hash=self._passwords.hash(password),
                        role=spec.role,
                        status="active",
                    )
                )
                created += 1
                continue

            user.name = spec.name
            user.role = spec.role
            user.status = "active"
            if not self._passwords.verify(password, user.password_hash):
                user.password_hash = self._passwords.hash(password)
            updated += 1

        try:
            await self._repository.commit()
        except IntegrityError:
            await self._repository.rollback()
            raise
        return SeedResult(created=created, updated=updated)
