"""Command-line entry point for development authentication seed data."""

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_factory
from app.modules.auth.repository import AuthRepository
from app.modules.auth.security import PasswordManager
from app.modules.auth.seed_service import AuthSeedService, SeedResult, SeedUserSpec

DEMO_PASSWORD = "12345678"
SEED_USERS = (
    SeedUserSpec(name="Demo Admin", email="admin@example.com", role="admin"),
    SeedUserSpec(name="Demo User", email="user@example.com", role="user"),
)


async def seed_auth_data(session: AsyncSession) -> SeedResult:
    """Seed the fixed development accounts using an existing database session."""
    service = AuthSeedService(AuthRepository(session), PasswordManager())
    return await service.seed_users(SEED_USERS, DEMO_PASSWORD)


async def run_seed() -> SeedResult:
    """Open a database session and seed development authentication data."""
    async with async_session_factory() as session:
        return await seed_auth_data(session)


def main() -> None:
    """Run the authentication seed command and print a concise result."""
    result = asyncio.run(run_seed())
    print(f"Authentication seed complete: created={result.created}, updated={result.updated}")


if __name__ == "__main__":
    main()
