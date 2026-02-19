from __future__ import annotations

from datetime import time
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None  # type: ignore


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Spotify
    SPOTIFY_CLIENT_ID: str = Field(default="", description="Spotify API Client ID")
    SPOTIFY_CLIENT_SECRET: str = Field(default="", description="Spotify API Client Secret")
    MARKET: str = Field(default="ES", description="Spotify market code (e.g., ES)")

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/spotify_news",
        description="SQLAlchemy database URL",
    )

    # Email (Gmail App Password)
    GMAIL_ADDRESS: str = Field(default="", description="Gmail address for sending/receiving")
    GMAIL_APP_PASSWORD: str = Field(default="", description="Gmail App Password")

    # Scheduling & behavior
    TIMEZONE: str = Field(default="Europe/Madrid")
    SCHEDULE_TIME: str = Field(default="09:00", description="Daily time HH:MM in local timezone")
    DRY_RUN: bool = Field(default=True, description="If true, do not send email; log/print instead")

    def tzinfo(self):
        if ZoneInfo is None:
            return None
        try:
            return ZoneInfo(self.TIMEZONE)
        except Exception:
            return ZoneInfo("UTC")


def get_settings() -> Settings:
    return Settings()
