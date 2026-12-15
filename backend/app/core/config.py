from functools import lru_cache
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "HR Copilot API"
    app_env: Literal["development", "test", "production"] = "development"
    app_debug: bool = False
    app_host: str = "0.0.0.0"
    app_port: int = Field(default=8000, ge=1, le=65535)
    database_url: str = "postgresql+psycopg://hr_copilot:change-me@localhost:5432/hr_copilot"
    company_timezone: str = "Europe/Chisinau"
    jwt_secret: str = Field(default="development-only-change-me-32chars", min_length=32)
    access_token_minutes: int = Field(default=15, ge=5, le=60)
    auth_cookie_name: str = "hr_access_token"
    csrf_cookie_name: str = "hr_csrf_token"
    cookie_secure: bool = False
    upload_dir: str = "uploads"
    max_cv_bytes: int = Field(default=10 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024)
    ai_mode: Literal["mock", "live"] = "mock"
    openai_api_key: str | None = None
    openai_model: str = "gpt-5-mini"
    ai_timeout_seconds: int = Field(default=30, ge=5, le=60)

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, value: str, info) -> str:
        if (
            info.data.get("app_env") == "production"
            and value == "development-only-change-me-32chars"
        ):
            raise ValueError("JWT_SECRET must be configured in production")
        return value

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must use PostgreSQL with the psycopg driver")
        return value

    @field_validator("company_timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as error:
            raise ValueError("COMPANY_TIMEZONE must be a valid IANA timezone") from error
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
