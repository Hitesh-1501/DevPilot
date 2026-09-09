import asyncio
import sys

import pytest
import pytest_asyncio

from app.core.config import settings
from app.database.session import engine


# Fix for Windows + Python 3.13: psycopg3 requires SelectorEventLoop, not ProactorEventLoop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


@pytest.fixture(autouse=True)
def disable_external_llm_for_tests(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)


@pytest_asyncio.fixture(autouse=True)
async def dispose_database_engine():
    yield
    await engine.dispose()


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