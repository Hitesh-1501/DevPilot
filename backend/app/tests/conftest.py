import asyncio
import sys

import pytest_asyncio

from app.core.config import settings
from app.core.redis import redis_client
from app.database.session import engine


# Fix for Windows + Python 3.13: psycopg3 requires SelectorEventLoop, not ProactorEventLoop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@pytest_asyncio.fixture(autouse=True)
async def use_mock_llm_client(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)
    yield


@pytest_asyncio.fixture(autouse=True)
async def dispose_database_engine():
    yield
    await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def dispose_redis_client():
    yield
    await redis_client.aclose()


import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app



@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        yield client