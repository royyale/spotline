"""Application settings. Loaded from environment / .env via pydantic-settings."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["dev", "test", "prod"] = "dev"
    database_url: str = "sqlite:///./spotline.db"

    # Security. See app/security.py for how these are used.
    phone_encryption_key: str | None = None
    phone_hash_pepper: str = "change-me"

    # Providers
    anthropic_api_key: str | None = None
    decoder_model: str = "claude-opus-5-5"
    intent_model: str = "claude-opus-5-5"
    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    twilio_from_number: str | None = None
    sms_adapter: Literal["fake", "twilio"] = "fake"

    # Human in the loop. Shown in replies that state a rule.
    navigator_name: str = "Bryson"
    navigator_phone: str = "312-555-0100"

    # Web SMS simulator (demo). The web router (/ and /try) is mounted with it. In a public
    # deployment set STAFF_PASSWORD so the console, reset, clock, queue and /nav need a password.
    simulator_enabled: bool = True
    staff_password: str | None = None

    # Feature flags (CLAUDE.md: every new feature behind a flag or with a fixture fallback)
    voice_enabled: bool = True  # Claude rewrites each turn's messages in the companion voice
    explore_enabled: bool = True
    spotted_enabled: bool = True
    intros_enabled: bool = True
    journeys_enabled: bool = True  # "start it": the way in, then check-ins until done

    # Background jobs (reminders, document expiry). Off in tests; on for the demo and prod.
    scheduler_enabled: bool = False

    # Document retention (compliance checklist: auto-expire unless saved)
    document_retention_days: int = 30
    documents_dir: str = "data/documents"


@lru_cache
def get_settings() -> Settings:
    return Settings()
