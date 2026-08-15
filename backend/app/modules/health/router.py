"""Health module HTTP routes."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.modules.health.schemas import HealthResponse
from app.modules.health.service import HealthService

router = APIRouter(prefix="/health", tags=["health"])


def get_health_service(settings: Annotated[Settings, Depends(get_settings)]) -> HealthService:
    """Create the health service for the current request.

    Args:
        settings: Application settings supplied by FastAPI.

    Returns:
        A configured health service.
    """
    return HealthService(settings)


@router.get("", response_model=HealthResponse)
def get_health(service: Annotated[HealthService, Depends(get_health_service)]) -> HealthResponse:
    """Return the API process health status.

    Args:
        service: Health business service supplied by FastAPI.

    Returns:
        The current process status.
    """
    return service.get_status()

