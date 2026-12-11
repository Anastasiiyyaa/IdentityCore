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

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://identity_user:identity_pass@localhost:5432/identity_db",
        alias="DATABASE_URL"
    )

    # Redis
    redis_url: str = Field(
        default="redis://:redis_pass@localhost:6379/0",
        alias="REDIS_URL"
    )

    # Security
    secret_key: str = Field(
        default="your-super-secret-key-change-in-production-min-32-chars",
        alias="SECRET_KEY"
    )
    access_token_expire_minutes: int = Field(
        default=30,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    # SMTP (Yandex)
    smtp_host: str = Field(default="smtp.yandex.ru", alias="SMTP_HOST")
    smtp_port: int = Field(default=465, alias="SMTP_PORT")
    smtp_user: str = Field(default="your-email@yandex.ru", alias="SMTP_USER")
    smtp_password: str = Field(default="your-app-password", alias="SMTP_PASSWORD")
    smtp_use_ssl: bool = Field(default=True, alias="SMTP_USE_SSL")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()