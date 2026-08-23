"""Authentication business logic and refresh-token rotation."""

import uuid
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

from app.modules.auth.exceptions import (
    DuplicateEmailError,
    InvalidCredentialsError,
    InvalidTokenError,
    RefreshTokenReuseError,
)
from app.modules.auth.models import RefreshToken, User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import LoginRequest, RegisterRequest, TokenPairResponse
from app.modules.auth.security import IssuedToken, PasswordManager, TokenManager


class AuthService:
    """Register users, authenticate credentials, and manage rotating sessions."""

    def __init__(
        self,
        repository: AuthRepository,
        password_manager: PasswordManager,
        token_manager: TokenManager,
    ) -> None:
        self._repository = repository
        self._passwords = password_manager
        self._tokens = token_manager

    async def register(self, request: RegisterRequest) -> User:
        """Create a unique user account with a one-way password hash."""
        email = self._normalize_email(str(request.email))
        if await self._repository.get_user_by_email(email) is not None:
            raise DuplicateEmailError("An account with this email already exists")

        user = User(
            name=request.name,
            email=email,
            password_hash=self._passwords.hash(request.password),
        )
        self._repository.add_user(user)
        try:
            await self._repository.flush()
            await self._repository.commit()
            await self._repository.refresh_user(user)
        except IntegrityError as error:
            await self._repository.rollback()
            raise DuplicateEmailError("An account with this email already exists") from error
        return user

    async def login(self, request: LoginRequest) -> TokenPairResponse:
        """Authenticate active credentials and create a new token family."""
        user = await self._repository.get_user_by_email(self._normalize_email(str(request.email)))
        if (
            user is None
            or not self._passwords.verify(request.password, user.password_hash)
            or user.status != "active"
        ):
            raise InvalidCredentialsError("Invalid email or password")
        return await self._create_token_pair(user.id, uuid.uuid4())

    async def authenticate_access_token(self, encoded_access_token: str) -> User:
        """Resolve an active user from a valid access token."""
        payload = self._tokens.decode(encoded_access_token, "access")
        user = await self._repository.get_user_by_id(uuid.UUID(payload["sub"]))
        if user is None or user.status != "active":
            raise InvalidTokenError("Invalid access token")
        return user

    async def get_active_user_by_email(self, email: str) -> User | None:
        """Return an active user by email for application-level seed workflows."""
        user = await self._repository.get_user_by_email(self._normalize_email(email))
        return user if user is not None and user.status == "active" else None

    async def rotate(self, encoded_refresh_token: str) -> TokenPairResponse:
        """Consume a refresh token exactly once and return its replacement pair."""
        payload = self._tokens.decode(encoded_refresh_token, "refresh")
        user_id = uuid.UUID(payload["sub"])
        current_hash = self._tokens.hash_jti(payload["jti"])
        current = await self._repository.get_refresh_token_for_update(current_hash)
        if current is None or current.user_id != user_id:
            raise InvalidTokenError("Invalid refresh token")
        if current.revoked_at is not None:
            await self._repository.revoke_family(current.family_id)
            await self._repository.commit()
            raise RefreshTokenReuseError("Refresh token reuse detected; session revoked")

        user = await self._repository.get_user_by_id(user_id)
        if user is None or user.status != "active":
            await self._repository.revoke_family(current.family_id)
            await self._repository.commit()
            raise InvalidTokenError("Invalid refresh token")

        issued_refresh = self._tokens.issue_refresh_token(user.id)
        replacement_hash = self._tokens.hash_jti(issued_refresh.jti)
        current.revoked_at = datetime.now(UTC)
        current.replaced_by_hash = replacement_hash
        self._repository.add_refresh_token(
            self._build_refresh_record(user.id, current.family_id, issued_refresh)
        )
        try:
            await self._repository.commit()
        except IntegrityError:
            await self._repository.rollback()
            raise InvalidTokenError("Could not rotate refresh token") from None
        return self._response(user.id, issued_refresh)

    async def logout(self, encoded_refresh_token: str) -> None:
        """Revoke the session family represented by a valid refresh token."""
        payload = self._tokens.decode(encoded_refresh_token, "refresh")
        token = await self._repository.get_refresh_token_for_update(
            self._tokens.hash_jti(payload["jti"])
        )
        if token is None or token.user_id != uuid.UUID(payload["sub"]):
            raise InvalidTokenError("Invalid refresh token")
        await self._repository.revoke_family(token.family_id)
        await self._repository.commit()

    async def _create_token_pair(
        self, user_id: uuid.UUID, family_id: uuid.UUID
    ) -> TokenPairResponse:
        issued_refresh = self._tokens.issue_refresh_token(user_id)
        self._repository.add_refresh_token(
            self._build_refresh_record(user_id, family_id, issued_refresh)
        )
        try:
            await self._repository.commit()
        except IntegrityError:
            await self._repository.rollback()
            raise InvalidTokenError("Could not create session") from None
        return self._response(user_id, issued_refresh)

    def _response(self, user_id: uuid.UUID, issued_refresh: IssuedToken) -> TokenPairResponse:
        return TokenPairResponse(
            access_token=self._tokens.issue_access_token(user_id),
            refresh_token=issued_refresh.encoded,
            expires_in=self._tokens.access_expires_in,
        )

    def _build_refresh_record(
        self, user_id: uuid.UUID, family_id: uuid.UUID, issued: IssuedToken
    ) -> RefreshToken:
        return RefreshToken(
            user_id=user_id,
            family_id=family_id,
            jti_hash=self._tokens.hash_jti(issued.jti),
            expires_at=issued.expires_at,
        )

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().casefold()
