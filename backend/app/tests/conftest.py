"""Pytest configuration for the DevPilot backend test-suite.

Test database safety
--------------------
The suite uses a separate database whose name ends in ``_test``
(default: ``<dev database name>_test``, or whatever
``TEST_DATABASE_URL`` says). It is created automatically, and the schema
is created from the SQLAlchemy models if it does not exist. Existing test
data is preserved between tests and test runs.

A hard guard refuses to run if the resolved database name doesn't end in
``_test`` - the suite can never touch development data.

All of this has to happen *before* anything imports ``app``, because
``app.core.config.settings`` and ``app.database.session.engine`` are
created at import time from ``DATABASE_URL``.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[2]

TEST_DATABASE_SUFFIX = "_test"


def _resolve_test_database_url() -> str:
    """Work out which database the test-suite should use."""

    explicit = os.environ.get("TEST_DATABASE_URL")

    if explicit:
        url = make_url(explicit)
    else:
        base = os.environ.get("DATABASE_URL") or dotenv_values(
            BACKEND_DIR / ".env"
        ).get("DATABASE_URL")

        if not base:
            raise pytest.UsageError(
                "DATABASE_URL (or TEST_DATABASE_URL) must be set so the "
                "tests know which PostgreSQL server to use."
            )

        url = make_url(base)

        if not (url.database or "").endswith(TEST_DATABASE_SUFFIX):
            url = url.set(
                database=f"{url.database}{TEST_DATABASE_SUFFIX}"
            )

    if not (url.database or "").endswith(TEST_DATABASE_SUFFIX):
        raise pytest.UsageError(
            "Refusing to run tests against database "
            f"'{url.database}': the test database name must end with "
            f"'{TEST_DATABASE_SUFFIX}' so dev data can never be touched."
        )

    return url.render_as_string(hide_password=False)


def _sync_url(url: str):
    """The same server/database through a synchronous psycopg driver."""

    return make_url(url).set(drivername="postgresql+psycopg")


def _ensure_test_database_exists(url: str) -> None:
    target = _sync_url(url)

    admin_engine = create_engine(
        target.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
    )

    try:
        with admin_engine.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": target.database},
            ).scalar()

            if not exists:
                connection.execute(
                    text(f'CREATE DATABASE "{target.database}"')
                )
    except Exception as error:  # pragma: no cover - environment problem
        raise pytest.UsageError(
            "Could not create/connect to the test database "
            f"'{target.database}': {error}"
        ) from error
    finally:
        admin_engine.dispose()


# --- Everything above must run before `app` is imported. -------------

TEST_DATABASE_URL = _resolve_test_database_url()

os.environ["DATABASE_URL"] = TEST_DATABASE_URL

_ensure_test_database_exists(TEST_DATABASE_URL)

# Fix for Windows + Python 3.13: psycopg3 requires SelectorEventLoop,
# not ProactorEventLoop.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.redis import redis_client  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import engine  # noqa: E402
from app.main import app as api_app  # noqa: E402
import app.models as app_models  # noqa: E402,F401  (registers every table on Base)

# Belt and braces: the app's own engine must be on the test database.
assert (make_url(settings.DATABASE_URL).database or "").endswith(
    TEST_DATABASE_SUFFIX
), "settings.DATABASE_URL does not point at a *_test database."


@pytest.fixture(scope="session", autouse=True)
def test_database_schema():
    """Create missing test tables without deleting existing test data."""

    sync_engine = create_engine(_sync_url(TEST_DATABASE_URL))

    try:
        Base.metadata.create_all(sync_engine)

        yield sync_engine
    finally:
        sync_engine.dispose()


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


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=api_app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        yield client
