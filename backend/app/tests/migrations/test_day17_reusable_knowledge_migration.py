import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app.database.session import engine as async_engine
from app.tests.api.test_workflows_api import _seed
from app.tests.conftest import BACKEND_DIR, TEST_DATABASE_URL, _sync_url


@pytest.mark.asyncio
async def test_reusable_knowledge_migration_preserves_legacy_analysis():
    seed = await _seed(tasks=[])
    sync_engine = create_engine(_sync_url(TEST_DATABASE_URL))
    with sync_engine.connect() as connection:
        analysis_id = connection.execute(text(
            "SELECT id FROM issue_analyses WHERE issue_id = ("
            "SELECT id FROM issues WHERE repository_id = :repository_id LIMIT 1"
            ") ORDER BY created_at DESC LIMIT 1"
        ), {"repository_id": seed["repository"]}).scalar_one()

    await async_engine.dispose()
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", str(_sync_url(TEST_DATABASE_URL)).replace("%", "%%"))
    try:
        command.downgrade(config, "d7e8f9a0b1c2")
        with sync_engine.connect() as connection:
            columns = {item["name"] for item in inspect(connection).get_columns("issue_analyses")}
            assert "reusable_knowledge" not in columns
            assert connection.execute(text(
                "SELECT status FROM issue_analyses WHERE id = :id"
            ), {"id": analysis_id}).scalar_one() == "completed"

        command.upgrade(config, "head")
        with sync_engine.connect() as connection:
            row = connection.execute(text(
                "SELECT status, reusable_knowledge FROM issue_analyses WHERE id = :id"
            ), {"id": analysis_id}).mappings().one()
            assert row["status"] == "completed"
            assert row["reusable_knowledge"] == []
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "e8f9a0b1c2d3"
    finally:
        command.upgrade(config, "head")
        sync_engine.dispose()
