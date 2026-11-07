from __future__ import annotations

import base64

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def production_settings(**overrides: object) -> Settings:
    encryption_key = base64.urlsafe_b64encode(bytes([7]) * 32).decode("ascii").rstrip("=")
    values: dict[str, object] = {
        "APP_ENV": "production",
        "DEBUG": False,
        "CORS_ORIGINS": "https://devpilot.example",
        "DATABASE_URL": "postgresql+psycopg://user:password@db/devpilot",
        "SECRET_KEY": "application-secret-that-is-at-least-32-characters",
        "JWT_SECRET_KEY": "jwt-signing-secret-that-is-distinct-and-long",
        "REDIS_URL": "redis://redis:6379/0",
        "GITHUB_CLIENT_ID": "client-id",
        "GITHUB_CLIENT_SECRET": "client-secret",
        "GITHUB_REDIRECT_URI": "https://api.devpilot.example/api/v1/auth/github/callback",
        "GITHUB_TOKEN_ENCRYPTION_KEYS": f"v1:{encryption_key}",
        "GITHUB_TOKEN_ACTIVE_KEY_ID": "v1",
        "GITHUB_TEST_ACCESS_TOKEN": "",
        "GITHUB_TOKEN": None,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_runtime_does_not_require_a_github_test_token() -> None:
    settings = production_settings()

    assert settings.GITHUB_TEST_ACCESS_TOKEN == ""


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"DEBUG": True}, "DEBUG must be disabled"),
        ({"CORS_ORIGINS": "*"}, "explicit trusted origins"),
        ({"JWT_SECRET_KEY": "change-me"}, "distinct and at least 32"),
        ({"GITHUB_TOKEN_ACTIVE_KEY_ID": "missing"}, "active key ID"),
        ({"GITHUB_TOKEN_ENCRYPTION_KEYS": "v1:not-a-32-byte-key"}, "32-byte base64url"),
        ({"GITHUB_ALLOW_LEGACY_PLAINTEXT_TOKENS": True}, "forbidden"),
        ({"GITHUB_TEST_ACCESS_TOKEN": "test-token"}, "must not be configured"),
    ],
)
def test_unsafe_production_configuration_fails_closed(
    override: dict[str, object], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        production_settings(**override)


def test_production_configuration_preserves_explicit_database_identity() -> None:
    settings = production_settings()

    assert settings.DATABASE_URL.endswith("@db/devpilot")
    assert settings.CORS_ORIGINS == "https://devpilot.example"
