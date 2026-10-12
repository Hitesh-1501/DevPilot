"""Run Day 4 checks only on a dedicated *_test database; never load live AI keys.

From repository root: backend/.venv/Scripts/python.exe backend/scripts/verify_day4.py
Pass pytest arguments after the script name. Database is preserved for inspection.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]


def configure():
    from dotenv import dotenv_values
    from sqlalchemy.engine import make_url
    from urllib.parse import urlparse, urlunparse

    values = dotenv_values(ROOT / "backend/.env")
    base = make_url(os.environ.get("DATABASE_URL") or values["DATABASE_URL"])
    # Match this checkout's development port remapping without changing its data.
    if base.host == "localhost" and base.port == 5432:
        base = base.set(port=5433)
    target = base.set(database="devpilot_day4_20261009_test", drivername="postgresql+asyncpg")
    assert target.database != base.database and target.database.endswith("_test")
    url = target.render_as_string(hide_password=False)
    os.environ.update(DATABASE_URL=url, TEST_DATABASE_URL=url, APP_ENV="test",
                      GEMINI_API_KEY="", OPENAI_API_KEY="", GITHUB_TOKEN="",
                      SECRET_KEY="day4-isolated-test-secret-never-production",
                      JWT_SECRET_KEY="day4-isolated-signing-key-never-production",
                      GITHUB_CLIENT_ID="day4-fake-client", GITHUB_CLIENT_SECRET="day4-fake-secret",
                      GITHUB_TEST_ACCESS_TOKEN="test-token-not-for-live-use")
    redis_base = urlparse(os.environ.get("REDIS_URL") or values.get("REDIS_URL") or "redis://localhost:6379/0")
    assert redis_base.path != "/13", "Select a test Redis database different from application Redis."
    os.environ["TEST_REDIS_URL"] = urlunparse(redis_base._replace(path="/13"))
    # Keep REDIS_URL separate until conftest's isolation guard has checked it.
    os.environ["REDIS_URL"] = urlunparse(redis_base)
    if sys.platform == "win32":
        import asyncio
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return target


def migrate(target):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text, MetaData
    from uuid import uuid4

    print("Connecting to dedicated Day 4 database...", flush=True)
    admin = create_engine(target.set(drivername="postgresql+psycopg", database="postgres"), isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 5})
    with admin.connect() as conn:
        if not conn.execute(text("SELECT 1 FROM pg_database WHERE datname=:name"), {"name": target.database}).scalar():
            conn.execute(text('CREATE DATABASE "devpilot_day4_20261009_test"'))
    admin.dispose()
    config = Config(str(ROOT / "backend/alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "backend/alembic"))
    engine = create_engine(target.set(drivername="postgresql+psycopg"), connect_args={"connect_timeout": 5})
    from sqlalchemy import inspect
    fresh = not inspect(engine).has_table("alembic_version")
    legacy_id = None
    if fresh:
        command.upgrade(config, "c7d2a9e4f1b3")
        metadata = MetaData()
        metadata.reflect(engine)
        with engine.begin() as conn:
            ids = [uuid4() for _ in range(6)]
            def insert(table, **data):
                conn.execute(metadata.tables[table].insert().values(**data))
            insert("users", id=ids[0], email="day4-legacy@example.test", username="day4_legacy")
            insert("github_accounts", id=ids[1], user_id=ids[0], github_id=91004001,
                   github_username="day4-fixture", access_token="fake-token")
            insert("repositories", id=ids[2], github_account_id=ids[1], github_id=91004002,
                   name="fixture", full_name="fixture/fixture", owner="fixture", visibility="private",
                   default_branch="main", html_url="https://example.test/fixture")
            insert("issues", id=ids[3], repository_id=ids[2], github_id=91004003, number=1,
                   title="Legacy migration fixture", state="open", html_url="https://example.test/1", labels=[], comments_count=0)
            insert("issue_analyses", id=ids[4], issue_id=ids[3], status="completed", model_used="mock",
                   problem_summary="Legacy analysis", affected_areas=[], recommendations=[])
            insert("engineering_plans", id=ids[5], issue_id=ids[3], analysis_id=ids[4], status="completed",
                   model_used="mock", summary="Legacy plan preserved", tasks=[], testing_strategy=[])
            legacy_id = ids[5]
    command.upgrade(config, "head")
    if legacy_id:
        with engine.connect() as conn:
            row = conn.execute(text("SELECT summary, review_details FROM engineering_plans WHERE id=:id"), {"id": legacy_id}).one()
            assert row.summary == "Legacy plan preserved" and row.review_details is None
        print("Migration compatibility: legacy row preserved with null review details.")
    engine.dispose()
    # Alembic imports settings before conftest resolves Redis. Pin the already
    # cached settings too, before any Redis client or application is imported.
    from app.core.config import settings
    settings.REDIS_URL = os.environ["TEST_REDIS_URL"]
    assert settings.DATABASE_URL == os.environ["TEST_DATABASE_URL"]
    print("Isolated database: devpilot_day4_20261009_test; Redis database: 13; live GitHub disabled.")


if __name__ == "__main__":
    target = configure()
    migrate(target)
    import pytest
    raise SystemExit(pytest.main(sys.argv[1:] or ["backend/app/tests", "-q"]))
