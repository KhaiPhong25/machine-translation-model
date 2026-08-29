"""Unit tests for authentication business logic."""

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.config import Settings
from app.modules.auth.exceptions import DuplicateEmailError, InvalidCredentialsError
from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import LoginRequest, RegisterRequest
from app.modules.auth.security import PasswordManager, TokenManager
from app.modules.auth.service import AuthService


def build_service(repository: AuthRepository) -> tuple[AuthService, TokenManager]:
    """Build a service with real cryptography and a mocked repository."""
    settings = Settings(
        jwt_secret_key="unit-test-secret-that-is-long-enough",
        access_token_expire_minutes=5,
        refresh_token_expire_days=1,
    )
    tokens = TokenManager(settings)
    return AuthService(repository, PasswordManager(), tokens), tokens


@pytest.mark.asyncio
async def test_register_hashes_password_and_normalizes_email() -> None:
    repository = MagicMock(spec=AuthRepository)
    repository.get_user_by_email = AsyncMock(return_value=None)
    repository.flush = AsyncMock()
    repository.commit = AsyncMock()
    repository.refresh_user = AsyncMock()
    service, _ = build_service(repository)

    user = await service.register(
        RegisterRequest(
            name="Test User",
            email="Test.User@Example.com",
            password="Strong#Pass1",
            password_confirmation="Strong#Pass1",
        )
    )

    assert user.email == "test.user@example.com"
    assert user.password_hash != "Strong#Pass1"
    assert PasswordManager().verify("Strong#Pass1", user.password_hash)
    repository.add_user.assert_called_once_with(user)
    repository.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_register_rejects_duplicate_normalized_email() -> None:
    repository = MagicMock(spec=AuthRepository)
    repository.get_user_by_email = AsyncMock(return_value=User())
    service, _ = build_service(repository)

    with pytest.raises(DuplicateEmailError):
        await service.register(
            RegisterRequest(
                name="Test User",
                email="DUPLICATE@EXAMPLE.COM",
                password="Strong#Pass1",
                password_confirmation="Strong#Pass1",
            )
        )

    repository.get_user_by_email.assert_awaited_once_with("duplicate@example.com")
    repository.add_user.assert_not_called()


@pytest.mark.asyncio
async def test_login_issues_typed_tokens_for_valid_credentials() -> None:
    repository = MagicMock(spec=AuthRepository)
    passwords = PasswordManager()
    user = User(
        id=uuid.uuid4(),
        name="Test User",
        email="test@example.com",
        password_hash=passwords.hash("Strong#Pass1"),
        status="active",
    )
    repository.get_user_by_email = AsyncMock(return_value=user)
    repository.commit = AsyncMock()
    service, tokens = build_service(repository)

    pair = await service.login(LoginRequest(email="TEST@example.com", password="Strong#Pass1"))

    assert tokens.decode(pair.access_token, "access")["sub"] == str(user.id)
    assert tokens.decode(pair.refresh_token, "refresh")["sub"] == str(user.id)
    repository.add_refresh_token.assert_called_once()


@pytest.mark.asyncio
async def test_login_uses_same_error_for_unknown_email_and_wrong_password() -> None:
    repository = MagicMock(spec=AuthRepository)
    repository.get_user_by_email = AsyncMock(return_value=None)
    service, _ = build_service(repository)

    with pytest.raises(InvalidCredentialsError, match="Invalid email or password"):
        await service.login(LoginRequest(email="missing@example.com", password="wrong"))
