"""Domain exceptions raised by authentication business logic."""


class AuthenticationError(Exception):
    """Base error safe to map to an authentication API response."""


class DuplicateEmailError(AuthenticationError):
    """Raised when registration uses an existing normalized email."""


class InvalidCredentialsError(AuthenticationError):
    """Raised when credentials cannot authenticate a user."""


class InvalidTokenError(AuthenticationError):
    """Raised when a token is invalid, expired, revoked, or has the wrong type."""


class RefreshTokenReuseError(InvalidTokenError):
    """Raised after a rotated refresh token is presented again."""
