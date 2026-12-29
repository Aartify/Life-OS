import pytest
from pydantic import ValidationError

from app.core.config import Settings

_PROD_DB = "postgresql+psycopg://user:pass@db.example.com:5432/lifeos?sslmode=require"
_PROD_SECRET = "a-unique-production-signing-secret-with-adequate-length"
_PROD_CORS = "https://life-os-new-one.vercel.app"


def test_production_requires_remote_postgres_secure_cookie_and_unique_secret() -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(
            _env_file=None,
            environment="production",
            debug=False,
            database_url="sqlite:///./lifeos.db",
            jwt_secret_key=_PROD_SECRET,
            cookie_secure=True,
            cors_origins=_PROD_CORS,
        )

    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(
            _env_file=None,
            environment="production",
            debug=False,
            database_url=_PROD_DB,
            cookie_secure=True,
            cors_origins=_PROD_CORS,
        )

    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        Settings(
            _env_file=None,
            environment="production",
            debug=False,
            database_url=_PROD_DB,
            jwt_secret_key=_PROD_SECRET,
            cookie_secure=False,
            cors_origins=_PROD_CORS,
        )


def test_production_accepts_secure_auth_settings() -> None:
    s = Settings(
        _env_file=None,
        environment="production",
        debug=False,
        database_url=_PROD_DB,
        jwt_secret_key=_PROD_SECRET,
        cookie_secure=True,
        cookie_samesite="none",
        cors_origins=_PROD_CORS,
    )
    assert s.cookie_secure is True
    assert s.auth_cookie_name == "lifeos_session"


def test_postgres_url_driver_normalization() -> None:
    s = Settings(_env_file=None, database_url="postgres://user:pass@db.example.com:5432/lifeos")
    assert s.database_url.startswith("postgresql+psycopg://")


def test_render_cors_origins_normalized() -> None:
    s = Settings(
        _env_file=None,
        environment="production",
        debug=False,
        database_url=_PROD_DB,
        jwt_secret_key=_PROD_SECRET,
        cookie_secure=True,
        cookie_samesite="none",
        cors_origins="https://lifeos-web.onrender.com/",
    )
    assert "https://lifeos-web.onrender.com" in s.cors_origin_list
