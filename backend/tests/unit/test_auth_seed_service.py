"""Unit tests for authentication seed-data business logic."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.security import PasswordManager
from app.modules.auth.seed_service import AuthSeedService, SeedUserSpec


@pytest.mark.asyncio
async def test_seed_service_creates_missing_user_with_hashed_password() -> None:
    repository = MagicMock(spec=AuthRepository)
    repository.get_user_by_email = AsyncMock(return_value=None)
    repository.commit = AsyncMock()
    service = AuthSeedService(repository, PasswordManager())

    result = await service.seed_users(
        (SeedUserSpec(name="Demo User", email="USER@example.com", role="user"),),
        "12345678",
    )

    assert result.created == 1
    assert result.updated == 0
    seeded_user = repository.add_user.call_args.args[0]
    assert seeded_user.email == "user@example.com"
    assert seeded_user.password_hash != "12345678"
    assert PasswordManager().verify("12345678", seeded_user.password_hash)
    repository.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_seed_service_restores_existing_user_attributes_and_password() -> None:
    repository = MagicMock(spec=AuthRepository)
    passwords = PasswordManager()
    existing = User(
        name="Changed Name",
        email="admin@example.com",
        password_hash=passwords.hash("Different#Pass1"),
        role="user",
        status="disabled",
    )
    repository.get_user_by_email = AsyncMock(return_value=existing)
    repository.commit = AsyncMock()
    service = AuthSeedService(repository, passwords)

    result = await service.seed_users(
        (SeedUserSpec(name="Demo Admin", email="admin@example.com", role="admin"),),
        "12345678",
    )

    assert result.created == 0
    assert result.updated == 1
    assert existing.name == "Demo Admin"
    assert existing.role == "admin"
    assert existing.status == "active"
    assert passwords.verify("12345678", existing.password_hash)
    repository.add_user.assert_not_called()
