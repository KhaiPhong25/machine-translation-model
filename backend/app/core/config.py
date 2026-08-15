"""Environment-based application settings."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="HTK_",
        extra="ignore",
    )

    app_name: str = "Medical Article Translation API"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/medical_translation"
    )


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings.

    Returns:
        Settings resolved from environment variables and defaults.
    """
    return Settings()
