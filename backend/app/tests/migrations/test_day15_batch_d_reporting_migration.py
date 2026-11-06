import uuid

import pytest
from alembic import command
from alembic.config import Config
from httpx import AsyncClient
from sqlalchemy import create_engine, inspect, text

from app.tests.conftest import BACKEND_DIR, TEST_DATABASE_URL, _sync_url
from app.database.session import AsyncSessionLocal, engine as async_engine
from app.models.reporting import SolutionKnowledge
from app.tests.api.test_workflows_api import _auth, _seed, _start_verified


def test_reporting_knowledge_migration_round_trip():
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", str(_sync_url(TEST_DATABASE_URL)).replace("%", "%%"))
    engine = create_engine(_sync_url(TEST_DATABASE_URL))
    try:
        with engine.connect() as connection:
            workflow_count = connection.execute(text("SELECT count(*) FROM workflow_runs")).scalar_one()
        command.downgrade(config, "b5c6d7e8f9a0")
        with engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            assert "workflow_report_artifacts" not in tables
            assert "solution_knowledge" not in tables
            assert connection.execute(text("SELECT count(*) FROM workflow_runs")).scalar_one() == workflow_count

        command.upgrade(config, "head")
        with engine.connect() as connection:
            inspector = inspect(connection)
            tables = set(inspector.get_table_names())
            assert {"workflow_report_artifacts", "solution_knowledge"} <= tables
            assert {item["name"] for item in inspector.get_unique_constraints("workflow_report_artifacts")} >= {
                "uq_workflow_report_evidence", "uq_workflow_report_version"
            }
            assert {item["name"] for item in inspector.get_unique_constraints("solution_knowledge")} >= {
                "uq_solution_knowledge_report"
            }
            assert {item["referred_table"] for item in inspector.get_foreign_keys("workflow_report_artifacts")} == {
                "workflow_runs", "repositories", "github_accounts"
            }
            assert {item["referred_table"] for item in inspector.get_foreign_keys("solution_knowledge")} >= {
                "workflow_report_artifacts", "workflow_runs", "repositories", "github_accounts",
                "issues", "workflow_review_decisions", "workflow_publications",
            }
            assert {item["name"] for item in inspector.get_indexes("workflow_report_artifacts")} >= {
                "ix_workflow_report_artifacts_workflow_id", "ix_workflow_report_artifacts_repository_id",
                "ix_workflow_report_artifacts_github_account_id",
            }
            assert connection.execute(text("SELECT count(*) FROM workflow_runs")).scalar_one() == workflow_count
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "e8f9a0b1c2d3"
    finally:
        command.upgrade(config, "head")
        engine.dispose()


@pytest.mark.asyncio
async def test_solution_knowledge_legacy_row_survives_foundation_round_trip(client: AsyncClient):
    seed = await _seed(tasks=[])
    run = await _start_verified(client, seed)
    report_response = await client.post(
        f"/api/v1/reports/{run['id']}/artifact", headers=_auth(seed)
    )
    assert report_response.status_code == 200
    report = report_response.json()
    legacy_id = uuid.uuid4()
    async with AsyncSessionLocal() as db:
        db.add(SolutionKnowledge(
            id=legacy_id, report_artifact_id=report["id"], workflow_id=run["id"],
            repository_id=seed["repository"], github_account_id=seed["account"],
            evidence_digest=report["evidence_digest"], title="Legacy solution",
            summary="Legacy reviewed solution summary.", keywords=["legacy"],
            source_revision=report["source_revision"], trust_label="untrusted_supplemental",
            schema_version=1, issue_context={}, solution_summary=None,
            lessons_learned=[], provenance=[],
        ))
        await db.commit()

    await async_engine.dispose()
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", str(_sync_url(TEST_DATABASE_URL)).replace("%", "%%"))
    sync_engine = create_engine(_sync_url(TEST_DATABASE_URL))
    try:
        command.downgrade(config, "c6d7e8f9a0b1")
        with sync_engine.connect() as connection:
            columns = {item["name"] for item in inspect(connection).get_columns("solution_knowledge")}
            assert "issue_context" not in columns
            row = connection.execute(text(
                "SELECT title, summary, evidence_digest FROM solution_knowledge WHERE id = :id"
            ), {"id": legacy_id}).mappings().one()
            assert row["title"] == "Legacy solution"
            assert row["summary"] == "Legacy reviewed solution summary."
            assert row["evidence_digest"] == report["evidence_digest"]

        command.upgrade(config, "head")
        with sync_engine.connect() as connection:
            row = connection.execute(text(
                "SELECT schema_version, issue_context, solution_summary, lessons_learned, provenance "
                "FROM solution_knowledge WHERE id = :id"
            ), {"id": legacy_id}).mappings().one()
            assert row["schema_version"] == 1
            assert row["issue_context"] == {}
            assert row["solution_summary"] is None
            assert row["lessons_learned"] == []
            assert row["provenance"] == []
    finally:
        command.upgrade(config, "head")
        sync_engine.dispose()
