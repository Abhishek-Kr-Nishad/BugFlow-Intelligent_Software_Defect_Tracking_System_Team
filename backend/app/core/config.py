from pathlib import Path
import secrets
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env files."""

    APP_NAME: str = "BugFlow API"
    APP_DESCRIPTION: str = "Software Issue Tracking and Resolution Platform"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # Database settings: either set DATABASE_URL directly or individual DB_* values.
    DATABASE_URL: Optional[str] = None
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 5432
    DB_NAME: Optional[str] = None
    DB_USER: Optional[str] = None
    DB_PASSWORD: Optional[str] = None

    # Security / JWT settings
    SECRET_KEY: Optional[str] = None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # CORS origins (comma-separated string or JSON list)
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Attachment upload configuration
    UPLOAD_DIR: str = str(_BACKEND_DIR / "uploads")
    MAX_ATTACHMENT_BYTES: int = 5 * 1024 * 1024

    # Optional Gemini API integration for AI defect triage (falls back offline when unset)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # Ephemeral fallback key for local dev/test when SECRET_KEY is unset (never used in production)
    _ephemeral_secret: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=(str(_BACKEND_DIR / ".env"), str(_ROOT_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def effective_secret_key(self) -> str:
        if self.SECRET_KEY:
            return self.SECRET_KEY
        if self.ENVIRONMENT.lower() == "production":
            raise ValueError("SECRET_KEY must be set in environment variables for production.")
        if self._ephemeral_secret is None:
            self._ephemeral_secret = secrets.token_urlsafe(32)
        return self._ephemeral_secret

    @property
    def resolved_database_url(self) -> Optional[str | URL]:
        if self.DATABASE_URL:
            url = self.DATABASE_URL.strip()
            # Ensure psycopg v3 driver is used if user supplied plain postgresql://
            if url.startswith("postgresql://"):
                url = url.replace("postgresql://", "postgresql+psycopg://", 1)
            return url

        if self.DB_USER and self.DB_PASSWORD is not None and self.DB_NAME:
            return URL.create(
                drivername="postgresql+psycopg",
                username=self.DB_USER,
                password=self.DB_PASSWORD,
                host=self.DB_HOST,
                port=self.DB_PORT,
                database=self.DB_NAME,
            )
        return None


settings = Settings()
