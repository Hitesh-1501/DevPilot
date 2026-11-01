from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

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
    GITHUB_TEST_ACCESS_TOKEN: str

    @model_validator(mode="after")
    def use_docker_postgres_in_development(self) -> "Settings":
        if self.APP_ENV == "development":
            self.DATABASE_URL = self.DATABASE_URL.replace(
                "localhost:5432",
                "localhost:5433",
            )
        return self

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings(**{})
