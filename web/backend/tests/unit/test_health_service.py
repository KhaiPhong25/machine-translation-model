"""Unit tests for the health service."""

from app.core.config import Settings
from app.modules.health.service import HealthService


def test_health_service_returns_configured_metadata() -> None:
    settings = Settings(app_name="Test API", app_env="test")

    response = HealthService(settings).get_status()

    assert response.status == "ok"
    assert response.service == "Test API"
    assert response.environment == "test"

