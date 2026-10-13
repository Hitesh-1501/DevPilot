"""Pytest configuration for the DevPilot backend test-suite.

Test database safety
--------------------
The suite uses a separate database whose name ends in ``_test``
(default: ``<dev database name>_pytest_test``, or whatever
``TEST_DATABASE_URL`` says). It is created automatically, and the schema
is upgraded through the real Alembic chain. Existing versioned test data is
preserved between tests and test runs; unversioned schemas are refused.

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
from urllib.parse import urlparse, urlunparse

import pytest
from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[2]

TEST_DATABASE_SUFFIX = "_test"
TEST_REDIS_DATABASE = 15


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
                database=f"{url.database}_pytest{TEST_DATABASE_SUFFIX}"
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


def _resolve_test_redis_url() -> str:
    """Use a Redis database that cannot be the application's database."""

    explicit = os.environ.get("TEST_REDIS_URL")
    base = os.environ.get("REDIS_URL") or dotenv_values(
        BACKEND_DIR / ".env"
    ).get("REDIS_URL") or "redis://localhost:6379/0"
    candidate = explicit

    if not candidate:
        parsed_base = urlparse(str(base))
        base_database = int(parsed_base.path.lstrip("/") or "0")
        test_database = (
            TEST_REDIS_DATABASE
            if base_database != TEST_REDIS_DATABASE
            else TEST_REDIS_DATABASE - 1
        )
        candidate = urlunparse(
            parsed_base._replace(path=f"/{test_database}")
        )

    parsed_base = urlparse(str(base))
    parsed_candidate = urlparse(str(candidate))
    if (
        parsed_candidate.hostname == parsed_base.hostname
        and parsed_candidate.port == parsed_base.port
        and parsed_candidate.path == parsed_base.path
    ):
        raise pytest.UsageError(
            "Refusing to run tests against the application Redis database. "
            "TEST_REDIS_URL must select a different Redis database."
        )

    return str(candidate)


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


def _upgrade_test_database(url: str) -> None:
    """Apply the real migration chain; never guess a baseline for legacy schemas."""
    sync_engine = create_engine(_sync_url(url))
    try:
        with sync_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
        if tables and "alembic_version" not in tables:
            raise pytest.UsageError(
                "The selected test database has tables but no Alembic version. "
                "Choose a fresh *_test database with TEST_DATABASE_URL; the suite "
                "will not stamp or destructively repair an unknown schema."
            )
    finally:
        sync_engine.dispose()

    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")


# --- Everything above must run before `app` is imported. -------------

TEST_DATABASE_URL = _resolve_test_database_url()
TEST_REDIS_URL = _resolve_test_redis_url()

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["REDIS_URL"] = TEST_REDIS_URL

if os.environ.get("RUN_LIVE_GITHUB_TESTS") != "1":
    os.environ["GITHUB_TEST_ACCESS_TOKEN"] = "test-token-not-for-live-use"

_ensure_test_database_exists(TEST_DATABASE_URL)
_upgrade_test_database(TEST_DATABASE_URL)

# Fix for Windows + Python 3.13: psycopg3 requires SelectorEventLoop,
# not ProactorEventLoop.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import pytest_asyncio  # noqa: E402
from redis import Redis as SyncRedis  # noqa: E402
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
assert settings.REDIS_URL == TEST_REDIS_URL


@pytest.fixture(scope="session", autouse=True)
def test_database_schema():
    """Create missing test tables without deleting existing test data."""

    sync_engine = create_engine(_sync_url(TEST_DATABASE_URL))

    try:
        Base.metadata.create_all(sync_engine)

        yield sync_engine
    finally:
        sync_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def isolated_test_redis():
    """Clear only the guarded test Redis database around the suite."""

    client = SyncRedis.from_url(TEST_REDIS_URL)
    client.flushdb()
    try:
        yield
    finally:
        client.flushdb()
        client.close()


def pytest_collection_modifyitems(config, items):
    if os.environ.get("RUN_LIVE_GITHUB_TESTS") == "1":
        return

    skip_live = pytest.mark.skip(
        reason="Set RUN_LIVE_GITHUB_TESTS=1 to call the live GitHub API."
    )
    for item in items:
        if "live_github" in item.keywords:
            item.add_marker(skip_live)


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
