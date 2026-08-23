"""Password hashing and JWT primitives for authentication."""

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings
from app.modules.auth.exceptions import InvalidTokenError


class PasswordManager:
    """Hash and verify passwords using Argon2id defaults."""

    def __init__(self) -> None:
        self._hasher = PasswordHasher()

    def hash(self, password: str) -> str:
        """Return a salted one-way password hash."""
        return self._hasher.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        """Return whether a password matches, including malformed-hash safety."""
        try:
            return self._hasher.verify(password_hash, password)
        except (VerificationError, InvalidHashError):
            return False


@dataclass(frozen=True)
class IssuedToken:
    """Encoded token plus claims needed for server-side persistence."""

    encoded: str
    jti: str
    expires_at: datetime


class TokenManager:
    """Issue and validate signed JWT access and refresh tokens."""

    def __init__(self, settings: Settings) -> None:
        self._secret = settings.jwt_secret_key
        self._algorithm = settings.jwt_algorithm
        self._access_lifetime = timedelta(minutes=settings.access_token_expire_minutes)
        self._refresh_lifetime = timedelta(days=settings.refresh_token_expire_days)

    @property
    def access_expires_in(self) -> int:
        """Return access-token lifetime in seconds."""
        return int(self._access_lifetime.total_seconds())

    def issue_access_token(self, user_id: uuid.UUID) -> str:
        """Create a short-lived access JWT for a user."""
        return self._issue(user_id, "access", self._access_lifetime).encoded

    def issue_refresh_token(self, user_id: uuid.UUID) -> IssuedToken:
        """Create a single-use refresh JWT for a user."""
        return self._issue(user_id, "refresh", self._refresh_lifetime)

    def decode(self, encoded: str, expected_type: Literal["access", "refresh"]) -> dict[str, Any]:
        """Validate a JWT signature, expiry, required claims, and token type."""
        try:
            payload = jwt.decode(
                encoded,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": ["sub", "jti", "type", "iat", "exp"]},
            )
        except jwt.InvalidTokenError as error:
            raise InvalidTokenError("Invalid or expired token") from error
        if payload.get("type") != expected_type:
            raise InvalidTokenError("Invalid token type")
        try:
            uuid.UUID(payload["sub"])
            uuid.UUID(payload["jti"])
        except (TypeError, ValueError) as error:
            raise InvalidTokenError("Invalid token claims") from error
        return payload

    @staticmethod
    def hash_jti(jti: str) -> str:
        """Hash a token identifier before database persistence."""
        return hashlib.sha256(jti.encode()).hexdigest()

    def _issue(
        self, user_id: uuid.UUID, token_type: Literal["access", "refresh"], lifetime: timedelta
    ) -> IssuedToken:
        now = datetime.now(UTC)
        expires_at = now + lifetime
        jti = str(uuid.uuid4())
        encoded = jwt.encode(
            {
                "sub": str(user_id),
                "jti": jti,
                "type": token_type,
                "iat": now,
                "exp": expires_at,
            },
            self._secret,
            algorithm=self._algorithm,
        )
        return IssuedToken(encoded=encoded, jti=jti, expires_at=expires_at)
