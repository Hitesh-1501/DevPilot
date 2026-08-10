from fastapi import FastAPI

from app.api.router import api_router
from app.config.settings import get_settings


settings = get_settings()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    debug=settings.debug,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


app.include_router(
    api_router,
    prefix=settings.api_v1_prefix,
)


@app.get(
    "/",
    tags=["Root"],
    summary="API root",
)
async def root() -> dict[str, str]:
    """Return basic information about the API."""

    return {
        "message": "Welcome to DevPilot API",
    }