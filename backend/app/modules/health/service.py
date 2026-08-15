"""Health module business logic."""

from app.core.config import Settings
from app.modules.health.schemas import HealthResponse


class HealthService:
    """Build application health information without infrastructure side effects."""

    def __init__(self, settings: Settings) -> None:
        """Initialize the service.

        Args:
            settings: Current application configuration.
        """
        self._settings = settings

    def get_status(self) -> HealthResponse:
        """Return the current API process status.

        Returns:
            A healthy process status response.
        """
        return HealthResponse(
            status="ok",
            service=self._settings.app_name,
            environment=self._settings.app_env,
        )

