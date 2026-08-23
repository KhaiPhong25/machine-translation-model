"""Unit tests for authentication input validation."""

import pytest
from pydantic import ValidationError

from app.modules.auth.schemas import RegisterRequest


@pytest.mark.parametrize(
    "password",
    [
        "Short#1",
        "NOLOWERCASE#1",
        "nouppercase#1",
        "NoNumber#",
        "NoSpecial1",
    ],
)
def test_registration_rejects_weak_password_variants(password: str) -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(
            name="Test User",
            email="test@example.com",
            password=password,
            password_confirmation=password,
        )


def test_registration_rejects_mismatched_confirmation() -> None:
    with pytest.raises(ValidationError, match="Password confirmation does not match"):
        RegisterRequest(
            name="Test User",
            email="test@example.com",
            password="Strong#Pass1",
            password_confirmation="Strong#Pass2",
        )
