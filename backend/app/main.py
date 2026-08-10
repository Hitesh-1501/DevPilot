from fastapi import FastAPI

from app.api.router import api_router
from app.config.settings import get_settings
from fastapi.middleware.cors import CORSMiddleware
from app.core.logging import setup_logging
from app.middleware.request_logging import request_logging_middleware


settings = get_settings()

setup_logging()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    debug=settings.debug,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.middleware("http")(request_logging_middleware)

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