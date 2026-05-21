"""Application settings loaded from environment / .env file."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime configuration for the FastAPI backend."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = Field(
        default="postgresql+psycopg2://vanta:vanta@localhost:5432/vanta",
        alias="DATABASE_URL",
    )
    uploads_dir: str = Field(default="uploads", alias="UPLOADS_DIR")
    models_dir: str = Field(default="models", alias="MODELS_DIR")
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, alias="MAX_UPLOAD_BYTES")
    allowed_extensions: List[str] = Field(
        default_factory=lambda: ["jpg", "jpeg", "png", "gif", "heic", "heif", "webp"],
        alias="ALLOWED_EXTENSIONS",
    )
    cors_origins: List[str] = Field(default_factory=lambda: ["*"], alias="CORS_ORIGINS")
    disclaimer: str = Field(
        default="This result is an AI-assisted estimation and is not a legal or forensic proof.",
        alias="DISCLAIMER",
    )
    public_base_url: str = Field(default="", alias="PUBLIC_BASE_URL")

    @field_validator("allowed_extensions", "cors_origins", mode="before")
    @classmethod
    def _split_csv(cls, value):
        if isinstance(value, str):
            parts = [item.strip().lower() for item in value.split(",") if item.strip()]
            return parts
        return value

    @property
    def uploads_path(self) -> Path:
        path = Path(self.uploads_dir)
        if not path.is_absolute():
            path = BACKEND_ROOT / path
        return path

    @property
    def originals_path(self) -> Path:
        return self.uploads_path / "originals"

    @property
    def thumbnails_path(self) -> Path:
        return self.uploads_path / "thumbnails"

    @property
    def models_path(self) -> Path:
        path = Path(self.models_dir)
        if not path.is_absolute():
            path = BACKEND_ROOT / path
        return path

    def ensure_dirs(self) -> None:
        for path in (self.originals_path, self.thumbnails_path, self.models_path):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    settings = Settings()
    settings.ensure_dirs()
    return settings
