import sys
from contextlib import asynccontextmanager
from pathlib import Path

if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


# Make repository-level packages available when started from backend/.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.redis import redis_client
from app.api.router import api_router
from app.core.exception_handlers import (
    app_exception_handler,
    github_exception_handler,
    unhandled_exception_handler,
)
from app.core.exceptions import AppException
from github.utils.exceptions import GitHubError
from app.core.logging import setup_logging
from app.middleware.request_logging import request_logging_middleware



setup_logging()


tags_metadata = [
    {
        "name": "Root",
        "description": "Basic API information.",
    },
    {
        "name": "Health",
        "description": "API availability and health checks.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # redis_client is a module-level singleton (see app/core/redis.py)
    # holding a pooled connection for the life of the process — close
    # it explicitly on shutdown rather than relying on GC, so restarts
    # (reloads in dev, deploys in prod) don't leak connections.
    await redis_client.aclose()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "Backend REST API for DevPilot, "
        "an AI-powered Engineering Execution Platform."
    ),
    openapi_tags=tags_metadata,
    debug=settings.DEBUG,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


app.add_exception_handler(
    AppException,
    app_exception_handler,
)

app.add_exception_handler(
    GitHubError,
    github_exception_handler,
)

app.add_exception_handler(
    Exception,
    unhandled_exception_handler,
)



app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.middleware("http")(request_logging_middleware)



app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX,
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
