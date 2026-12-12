"""Shared configuration using Pydantic Settings."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database (owned by account_service)
    database_url: str = Field(
        default="postgresql+asyncpg://identity_user:identity_pass@localhost:5432/identity_db",
        alias="DATABASE_URL"
    )

    # Redis for sessions (owned by auth_service)
    redis_url: str = Field(
        default="redis://:redis_pass@localhost:6379/0",
        alias="REDIS_URL"
    )

    # Redis for account ephemeral data (reset tokens, verification codes)
    account_redis_url: str = Field(
        default="redis://:redis_pass@localhost:6379/1",
        alias="ACCOUNT_REDIS_URL"
    )

    # Session lifetime
    access_token_expire_minutes: int = Field(
        default=30,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    # Internal service-to-service authentication
    internal_api_token: str = Field(
        default="change-me-internal-service-token",
        alias="INTERNAL_API_TOKEN"
    )

    # Service discovery (internal HTTP endpoints)
    auth_service_url: str = Field(
        default="http://localhost:8001",
        alias="AUTH_SERVICE_URL"
    )
    account_service_url: str = Field(
        default="http://localhost:8002",
        alias="ACCOUNT_SERVICE_URL"
    )
    notification_service_url: str = Field(
        default="http://localhost:8003",
        alias="NOTIFICATION_SERVICE_URL"
    )

    # Public frontend base URL (used to build password-reset links)
    frontend_url: str = Field(
        default="http://localhost:3000",
        alias="FRONTEND_URL"
    )

    # SMTP (Yandex) - used only by notification_service
    smtp_host: str = Field(default="smtp.yandex.ru", alias="SMTP_HOST")
    smtp_port: int = Field(default=465, alias="SMTP_PORT")
    smtp_user: str = Field(default="your-email@yandex.ru", alias="SMTP_USER")
    smtp_password: str = Field(default="your-app-password", alias="SMTP_PASSWORD")
    smtp_use_ssl: bool = Field(default=True, alias="SMTP_USE_SSL")

    @property
    def session_ttl_seconds(self) -> int:
        """Session TTL in seconds derived from the single source of truth."""
        return self.access_token_expire_minutes * 60


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
