from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(_ROOT_DIR / ".env", _BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "LifeOS"
    environment: Literal["development", "test", "testing", "production"] = "development"
    debug: bool = False

    database_url: str = (
        "postgresql+psycopg://lifeos:lifeos_dev_password@localhost:5432/lifeos"
    )

    jwt_secret_key: str = "dev-only-insecure-secret-change-me-before-production-32bytes"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    auth_cookie_name: str = "lifeos_session"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None

    cors_origins: str = "http://localhost:5173"
    api_v1_prefix: str = "/api/v1"

    llm_provider: Literal["none", "gemini", "openai", "anthropic"] = "none"
    llm_api_key: str = ""
    llm_model: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

        if self.environment != "production":
            origins.extend(("http://localhost:5173", "http://127.0.0.1:5173"))

        origins.append("https://life-os-new-one.vercel.app")
        return list(dict.fromkeys(origins))

    @property
    def llm_configured(self) -> bool:
        return self.llm_provider != "none" and bool(self.llm_api_key.strip())

    @field_validator("jwt_secret_key")
    @classmethod
    def check_secret_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("JWT_SECRET_KEY must not be empty.")
        return value

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql+psycopg2://"):
            return value.replace("postgresql+psycopg2://", "postgresql+psycopg://", 1)
        return value

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true when COOKIE_SAMESITE is none.")

        if self.environment != "production":
            return self

        parsed_database_url = urlparse(self.database_url)
        if (
            parsed_database_url.scheme != "postgresql+psycopg"
            or not parsed_database_url.hostname
            or parsed_database_url.hostname in {"localhost", "127.0.0.1", "::1"}
        ):
            raise ValueError(
                "Production requires a persistent, remotely hosted PostgreSQL DATABASE_URL."
            )

        secret = self.jwt_secret_key.strip()
        if (
            len(secret) < 32
            or "change-me" in secret.lower()
            or "dev-only" in secret.lower()
        ):
            raise ValueError(
                "Production requires a unique JWT_SECRET_KEY of at least 32 characters."
            )

        if self.debug:
            raise ValueError("DEBUG must be false in production.")

        if not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true in production.")

        origins = self.cors_origin_list
        if (
            not origins
            or "*" in origins
            or any(not origin.startswith("https://") for origin in origins)
        ):
            raise ValueError(
                "Production CORS_ORIGINS must contain explicit HTTPS frontend origins."
            )

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
