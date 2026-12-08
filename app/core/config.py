"""
Central application configuration.

All environment variables are read here through pydantic-settings.
Every other module imports `settings` from this file.
Never call os.getenv() directly in other modules.
"""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables / .env file.

    pydantic-settings automatically reads from the .env file (if present)
    and from actual environment variables. Environment variables take priority.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # Ignore unknown env vars silently
    )

    # ── Application ───────────────────────────────────────────
    app_name: str = "Ethio Exam Assistant"
    app_env: str = "development"
    debug: bool = True

    # ── FastAPI ───────────────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    webhook_secret: str = "change-me-in-production"

    # ── Telegram ──────────────────────────────────────────────
    telegram_bot_token: str = ""
    webhook_base_url: str = ""

    # ── PostgreSQL ────────────────────────────────────────────
    # Async URL used by SQLAlchemy at runtime
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/ethio_exam_db"
    # Sync URL used only by Alembic (Alembic does not support asyncpg)
    database_url_sync: str = "postgresql+psycopg2://postgres:password@localhost:5432/ethio_exam_db"

    # ── Groq AI ───────────────────────────────────────────────
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    groq_max_tokens: int = 1024
    groq_temperature: float = 0.3

    # ── Admin ─────────────────────────────────────────────────
    # Stored as a comma-separated string in .env, parsed into a list here
    admin_telegram_ids: str = ""

    @field_validator("app_env")
    @classmethod
    def validate_env(cls, v: str) -> str:
        allowed = {"development", "production", "testing"}
        if v not in allowed:
            raise ValueError(f"app_env must be one of {allowed}")
        return v

    @property
    def admin_ids(self) -> List[int]:
        """Return admin Telegram IDs as a list of integers."""
        if not self.admin_telegram_ids:
            return []
        return [
            int(id_.strip())
            for id_ in self.admin_telegram_ids.split(",")
            if id_.strip().isdigit()
        ]

    @property
    def webhook_url(self) -> str:
        """Full webhook URL that Telegram will POST updates to."""
        return f"{self.webhook_base_url.rstrip('/')}/webhook"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return the cached Settings instance.

    Using lru_cache means Settings is only instantiated once per process,
    not on every import. This is important because reading .env on every
    access would be wasteful.
    """
    return Settings()


# Module-level singleton — import this everywhere
settings: Settings = get_settings()
