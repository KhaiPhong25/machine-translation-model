"""Integration tests for authentication API, repository, and database flows."""

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.database import get_database_session
from app.core.models import Base
from app.main import app
from app.modules.auth.models import RefreshToken, User
from app.modules.auth.security import PasswordManager
from app.modules.auth.seed import seed_auth_data


@pytest.fixture
async def database_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Provide an isolated in-memory database with authentication tables."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    await engine.dispose()


@pytest.fixture
async def client(
    database_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    """Provide an API client wired to the isolated database."""

    async def override_database_session() -> AsyncIterator[AsyncSession]:
        async with database_factory() as session:
            yield session

    app.dependency_overrides[get_database_session] = override_database_session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def registration_payload(email: str = "user@example.com") -> dict[str, str]:
    """Return a valid registration request body."""
    return {
        "name": "Example User",
        "email": email,
        "password": "Strong#Pass1",
        "password_confirmation": "Strong#Pass1",
    }


async def register_and_login(client: AsyncClient) -> dict[str, object]:
    """Create a user and return a successful token response body."""
    registration = await client.post("/api/v1/auth/register", json=registration_payload())
    assert registration.status_code == 201
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "USER@EXAMPLE.COM", "password": "Strong#Pass1"},
    )
    assert response.status_code == 200
    return response.json()


@pytest.mark.asyncio
async def test_register_persists_hash_and_hides_it_from_response(
    client: AsyncClient, database_factory: async_sessionmaker[AsyncSession]
) -> None:
    response = await client.post(
        "/api/v1/auth/register", json=registration_payload("MixedCase@Example.com")
    )

    assert response.status_code == 201
    assert response.json()["email"] == "mixedcase@example.com"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()
    async with database_factory() as session:
        user = (await session.execute(select(User))).scalar_one()
    assert user.password_hash != "Strong#Pass1"
    assert user.password_hash.startswith("$argon2")


@pytest.mark.asyncio
async def test_register_rejects_duplicate_email_case_insensitively(client: AsyncClient) -> None:
    first = await client.post("/api/v1/auth/register", json=registration_payload())
    duplicate = await client.post(
        "/api/v1/auth/register", json=registration_payload("USER@EXAMPLE.COM")
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "changes",
    [
        {"email": "not-an-email"},
        {"name": "   "},
        {"password": "weak", "password_confirmation": "weak"},
        {"password_confirmation": "Different#Pass1"},
    ],
)
async def test_register_rejects_invalid_edge_cases(
    client: AsyncClient, changes: dict[str, str]
) -> None:
    payload = registration_payload()
    payload.update(changes)

    response = await client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_returns_jwt_pair_and_rejects_bad_credentials(client: AsyncClient) -> None:
    pair = await register_and_login(client)
    bad_password = await client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "incorrect"},
    )
    unknown_user = await client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.com", "password": "incorrect"},
    )

    assert pair["token_type"] == "bearer"
    assert pair["access_token"] != pair["refresh_token"]
    assert pair["expires_in"] == 900
    assert bad_password.status_code == 401
    assert unknown_user.status_code == 401
    assert bad_password.json()["detail"] == unknown_user.json()["detail"]


@pytest.mark.asyncio
async def test_refresh_rotates_token_and_reuse_revokes_whole_family(client: AsyncClient) -> None:
    original_pair = await register_and_login(client)
    rotated = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_pair["refresh_token"]},
    )
    reused = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_pair["refresh_token"]},
    )
    replacement_after_reuse = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated.json()["refresh_token"]},
    )

    assert rotated.status_code == 200
    assert rotated.json()["refresh_token"] != original_pair["refresh_token"]
    assert reused.status_code == 401
    assert "reuse detected" in reused.json()["detail"]
    assert replacement_after_reuse.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rejects_malformed_and_access_tokens(client: AsyncClient) -> None:
    pair = await register_and_login(client)

    malformed = await client.post("/api/v1/auth/refresh", json={"refresh_token": "not-a-jwt"})
    wrong_type = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": pair["access_token"]}
    )

    assert malformed.status_code == 401
    assert wrong_type.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_session_family(
    client: AsyncClient, database_factory: async_sessionmaker[AsyncSession]
) -> None:
    pair = await register_and_login(client)

    logout = await client.post("/api/v1/auth/logout", json={"refresh_token": pair["refresh_token"]})
    refresh_after_logout = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": pair["refresh_token"]}
    )

    assert logout.status_code == 204
    assert refresh_after_logout.status_code == 401
    async with database_factory() as session:
        revoked_count = await session.scalar(
            select(func.count())
            .select_from(RefreshToken)
            .where(RefreshToken.revoked_at.is_not(None))
        )
    assert revoked_count == 1


@pytest.mark.asyncio
async def test_auth_seed_is_idempotent_and_creates_login_ready_accounts(
    client: AsyncClient, database_factory: async_sessionmaker[AsyncSession]
) -> None:
    async with database_factory() as session:
        first_result = await seed_auth_data(session)
    async with database_factory() as session:
        second_result = await seed_auth_data(session)
        users = (await session.execute(select(User).order_by(User.email))).scalars().all()

    assert first_result.created == 2
    assert second_result.created == 0
    assert second_result.updated == 2
    assert [(user.email, user.role) for user in users] == [
        ("admin@example.com", "admin"),
        ("user@example.com", "user"),
    ]
    assert all(PasswordManager().verify("12345678", user.password_hash) for user in users)

    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "12345678"},
    )
    user_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "12345678"},
    )
    assert admin_login.status_code == 200
    assert user_login.status_code == 200
