import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_requires_secure_cookie_and_unique_secret() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(environment="production")

    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        Settings(
            environment="production",
            jwt_secret_key="a-unique-production-signing-secret-with-adequate-length",
            cookie_secure=False,
        )


def test_production_accepts_secure_auth_settings() -> None:
    settings = Settings(
        environment="production",
        jwt_secret_key="a-unique-production-signing-secret-with-adequate-length",
        cookie_secure=True,
    )
    assert settings.cookie_secure is True