"""
Application settings for the Payment Core Demo Service.

This module centralizes all configuration using Pydantic Settings v2.
All values can be overridden via environment variables or .env file.
"""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Core configuration for the Payment Core Service.
    """

    # Environment
    APP_ENV: str = Field(
        default="development",
        description="Application environment: development, testing, staging, production"
    )

    # Logging
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )

    # AsyncPG connection strings
    ASYNCPG_DSN_LOCAL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/postgres",
        description="AsyncPG DSN for local development"
    )

    ASYNCPG_DSN_DOCKER: str = Field(
        default="postgresql://postgres:postgres@db:5432/postgres",
        description="AsyncPG DSN for Docker"
    )

    # CORS
    CORS_ORIGINS: list[str] = Field(
        default=[
            "http://localhost:3000",
            "http://localhost:8080",
            "http://127.0.0.1:3000",
        ],
        description="Allowed CORS origins for frontend applications",
    )

    # Security
    IDEMPOTENCY_KEY_HEADER: str = "X-Idempotency-Key"

    # Pydantic Config
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",           # ignore unknown environment variables
    )

    # Helper Methods
    def is_production(self) -> bool:
        """Return True if running in production environment."""
        return self.APP_ENV.lower() == "production"

    def is_development(self) -> bool:
        """Return True if running in development environment."""
        return self.APP_ENV.lower() == "development"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """
        Parses a comma-separated string from environment variables into a list.
        """
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

# Global instance
settings = Settings()
