from pydantic_settings import BaseSettings, SettingsConfigDict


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

    GITHUB_TOKEN: str | None = None

    GITHUB_CLIENT_ID: str
    GITHUB_CLIENT_SECRET: str
    GITHUB_REDIRECT_URI: str
    GITHUB_OAUTH_SCOPES: str = "read:user,user:email"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()