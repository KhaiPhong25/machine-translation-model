"""Health endpoint response schemas."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Public health status response."""

    status: Literal["ok"]
    service: str
    environment: str

