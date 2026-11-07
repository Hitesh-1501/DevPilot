import base64
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]



class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""


    APP_NAME: str = "DevPilot API"

    APP_ENV: str = "development"

    DEBUG: bool = True

    API_V1_PREFIX: str = "/api/v1"

    CORS_ORIGINS: str = "http://localhost:5173"

    DATABASE_URL: str

    SECRET_KEY: str

    JWT_SECRET_KEY: str

    REDIS_URL: str = "redis://localhost:6379/0"

    FRONTEND_OAUTH_CALLBACK_URL: str = (
    "http://localhost:5173/auth/github/callback"
    )
    
    JWT_ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    OPENAI_API_KEY: str | None = None


    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-3.6-flash"

    TEST_RUNNER_ENABLED: bool = False
    TEST_RUNNER_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_JAVASCRIPT_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_TYPESCRIPT_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_JAVA_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_KOTLIN_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_GO_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_RUST_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_C_IMAGE_DIGEST: str | None = None
    TEST_RUNNER_CPP_IMAGE_DIGEST: str | None = None

    GITHUB_TOKEN: str | None = None

    GITHUB_CLIENT_ID: str
    GITHUB_CLIENT_SECRET: str
    GITHUB_REDIRECT_URI: str
    GITHUB_OAUTH_SCOPES: str = "read:user,user:email"
    GITHUB_PRIVATE_OAUTH_SCOPES: str = "read:user,user:email,repo"
    # Comma-separated key_id:base64url-encoded-32-byte-key entries. Keys are
    # supplied by deployment configuration and never stored in the database.
    GITHUB_TOKEN_ENCRYPTION_KEYS: str = ""
    GITHUB_TOKEN_ACTIVE_KEY_ID: str = ""
    # Temporary migration-only escape hatch. Production must keep this false.
    GITHUB_ALLOW_LEGACY_PLAINTEXT_TOKENS: bool = False
    GITHUB_API_VERSION: str = "2026-03-10"
    GITHUB_API_BASE_URL: str = "https://api.github.com"
    # Test fixtures may opt in to a synthetic or separately authorized token.
    # The running application must never require a test credential.
    GITHUB_TEST_ACCESS_TOKEN: str = ""

    @model_validator(mode="after")
    def use_docker_postgres_in_development(self) -> "Settings":
        if self.APP_ENV == "development":
            self.DATABASE_URL = self.DATABASE_URL.replace(
                "localhost:5432",
                "localhost:5433",
            )
        if self.APP_ENV.strip().lower() in {"production", "prod"}:
            origins = {
                origin.strip()
                for origin in self.CORS_ORIGINS.split(",")
                if origin.strip()
            }
            if self.DEBUG:
                raise ValueError("DEBUG must be disabled in production.")
            if not origins or "*" in origins:
                raise ValueError(
                    "Production CORS_ORIGINS must contain explicit trusted origins."
                )
            unsafe_secrets = {"", "change-me", "changeme", "secret"}
            if (
                len(self.SECRET_KEY) < 32
                or len(self.JWT_SECRET_KEY) < 32
                or self.SECRET_KEY.lower() in unsafe_secrets
                or self.JWT_SECRET_KEY.lower() in unsafe_secrets
                or self.SECRET_KEY == self.JWT_SECRET_KEY
            ):
                raise ValueError(
                    "Production application and JWT secrets must be distinct and at least 32 characters."
                )
            key_ids: set[str] = set()
            for item in self.GITHUB_TOKEN_ENCRYPTION_KEYS.split(","):
                item = item.strip()
                if not item:
                    continue
                key_id, separator, encoded = item.partition(":")
                try:
                    decoded = base64.urlsafe_b64decode(
                        encoded.strip() + "=" * (-len(encoded.strip()) % 4)
                    )
                except (ValueError, TypeError):
                    decoded = b""
                if not separator or not key_id.strip() or len(decoded) != 32:
                    raise ValueError(
                        "Production GitHub credential encryption keys must be valid 32-byte base64url values."
                    )
                key_ids.add(key_id.strip())
            if not self.GITHUB_TOKEN_ACTIVE_KEY_ID or self.GITHUB_TOKEN_ACTIVE_KEY_ID not in key_ids:
                raise ValueError(
                    "Production GitHub credential encryption keys and an active key ID are required."
                )
            if self.GITHUB_ALLOW_LEGACY_PLAINTEXT_TOKENS:
                raise ValueError(
                    "Legacy plaintext GitHub credentials are forbidden in production."
                )
            if self.GITHUB_TEST_ACCESS_TOKEN or self.GITHUB_TOKEN:
                raise ValueError(
                    "Test or legacy GitHub tokens must not be configured in production."
                )
        return self

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings(**{})
