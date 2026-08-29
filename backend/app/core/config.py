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
    openapi_url: str = "/openapi.json"
    docs_url: str = "/docs"
    redoc_url: str = "/redoc"
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/medical_translation"
    )
    jwt_secret_key: str = "development-only-change-this-jwt-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=15, gt=0)
    refresh_token_expire_days: int = Field(default=7, gt=0)
    cors_allowed_origins: str = "http://localhost:3000"
    translation_model_id: str = "NguyenAn05/MedEV-MADLAD400-3B-LoRA"
    translation_chunk_word_limit: int = Field(default=120, ge=1, le=200)
    translation_max_new_tokens: int = Field(default=200, ge=1, le=512)
    translation_endpoint_url: str | None = None
    translation_endpoint_token: str | None = None
    translation_request_timeout_seconds: float = Field(default=120, gt=0, le=600)

    @property
    def cors_origins(self) -> tuple[str, ...]:
        """Return normalized browser origins allowed to call the API."""
        return tuple(
            origin.strip().rstrip("/")
            for origin in self.cors_allowed_origins.split(",")
            if origin.strip()
        )


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings.

    Returns:
        Settings resolved from environment variables and defaults.
    """
    return Settings()
