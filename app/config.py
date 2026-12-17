"""Application settings.

Settings are read from environment variables (or from a local ".env" file).
Nothing secret is hardcoded here.
"""

import logging
import secrets
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("train_radar")

# Every endpoint lives under this prefix.
API_V1_PREFIX = "/api/v1"

# Shown in responses so nobody mistakes the demo for real railway data.
DEMO_DATA_NOTICE = (
    "DEMO DATA: train positions are simulated sample data for a college project. "
    "They are NOT real-time railway data."
)

DEFAULT_CORS_ORIGINS = (
    "http://localhost:3000,http://localhost:5500,http://localhost:8080,"
    "http://127.0.0.1:3000,http://127.0.0.1:5500,http://127.0.0.1:8080"
)

_PLACEHOLDER_SECRET = "change-this-secret"


class Settings(BaseSettings):
    """All configurable values of the application."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "Train Radar API"
    app_version: str = "1.0.0"

    database_url: str = "sqlite:///./train_radar.db"

    # If no SECRET_KEY is provided we generate a random one (never a hardcoded one).
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # How many rounds of hashing are used for passwords.
    password_hash_iterations: int = Field(default=600_000, ge=1000)

    # Stored as a plain comma-separated string; use `cors_origin_list` to get a list.
    cors_origins: str = DEFAULT_CORS_ORIGINS

    seed_demo_data: bool = True

    # Optional one-time bootstrap account. Supply credentials through the host's
    # environment settings; never commit account passwords to source control.
    default_account_name: str = "Gaurav"
    default_account_email: str | None = None
    default_account_password: str | None = None

    # RailRadar API configuration
    railradar_api_key: str | None = None
    railradar_base_url: str = "https://api.railradar.in"
    realtime_train_provider: str = "demo"
    railway_mcp_url: str = "https://indian-railways-live-status.fastmcp.app/mcp"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"


    @field_validator("secret_key")
    @classmethod
    def replace_weak_secret(cls, value: str) -> str:
        """Never run with an empty or example secret key."""
        if not value.strip() or value.strip() == _PLACEHOLDER_SECRET:
            logger.warning(
                "SECRET_KEY is not set to a real value. Using a random temporary key; "
                "login tokens will stop working when the server restarts."
            )
            return secrets.token_urlsafe(48)
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Create the settings once and reuse them."""
    return Settings()

