"""Request and response schemas for authentication endpoints."""

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class RegisterRequest(BaseModel):
    """Validated account-registration payload."""

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    password_confirmation: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Reject a display name that only contains whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name must not be blank")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password_policy(cls, value: str) -> str:
        """Enforce the configured minimum password complexity."""
        requirements = (
            re.search(r"[a-z]", value),
            re.search(r"[A-Z]", value),
            re.search(r"\d", value),
            re.search(r"[^A-Za-z0-9]", value),
        )
        if not all(requirements):
            raise ValueError(
                "Password must contain lowercase, uppercase, number, and special character"
            )
        return value

    @model_validator(mode="after")
    def validate_password_confirmation(self) -> "RegisterRequest":
        """Ensure password confirmation matches the original password."""
        if self.password != self.password_confirmation:
            raise ValueError("Password confirmation does not match")
        return self


class LoginRequest(BaseModel):
    """Email and password credentials."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Refresh token submitted for rotation."""

    refresh_token: str = Field(min_length=1)


class UserResponse(BaseModel):
    """Safe public representation of a user account."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: EmailStr
    role: str
    status: str
    created_at: datetime


class TokenPairResponse(BaseModel):
    """Bearer access token and single-use refresh token."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
