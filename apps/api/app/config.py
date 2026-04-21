"""Application configuration via env vars."""
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    environment: Literal["local", "staging", "production"] = "local"
    log_level: str = "INFO"
    api_port: int = 8000

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_jwt_secret: str = ""

    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_monthly_budget_usd: float = 50.0

    osrm_url: str = "http://localhost:5000"
    osrm_cloud_fallback_url: str = ""
    stadia_api_key: str = ""

    redis_url: str = "redis://localhost:6379/0"

    sentry_dsn: str = ""
    open_meteo_base_url: str = "https://api.open-meteo.com/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
