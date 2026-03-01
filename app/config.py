from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Personal Agent Local"
    app_env: str = "development"
    app_secret_key: str = Field(default="change-me-in-env")
    app_disable_scheduler: bool = False

    allowed_user_email: str = Field(default="")
    dev_auth_email: str = Field(default="")

    timezone: str = "Australia/Sydney"
    data_dir: Path = Path("data")

    firestore_project_id: str = "personal-agent-local"
    firestore_use_emulator: bool = True
    firestore_emulator_host: str = "127.0.0.1:8080"

    google_client_id: str = ""
    google_client_secret: str = ""
    google_oauth_redirect_uri: str = "http://localhost:8000/auth/google/callback"

    openai_api_key: str = ""
    x_bearer_token: str = ""

    email_fallback_to: str = ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
