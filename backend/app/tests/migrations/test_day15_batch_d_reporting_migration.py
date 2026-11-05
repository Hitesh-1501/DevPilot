from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app.tests.conftest import BACKEND_DIR, TEST_DATABASE_URL, _sync_url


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
            assert {item["referred_table"] for item in inspector.get_foreign_keys("solution_knowledge")} == {
                "workflow_report_artifacts", "workflow_runs", "repositories", "github_accounts"
            }
            assert {item["name"] for item in inspector.get_indexes("workflow_report_artifacts")} >= {
                "ix_workflow_report_artifacts_workflow_id", "ix_workflow_report_artifacts_repository_id",
                "ix_workflow_report_artifacts_github_account_id",
            }
            assert connection.execute(text("SELECT count(*) FROM workflow_runs")).scalar_one() == workflow_count
            assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "c6d7e8f9a0b1"
    finally:
        command.upgrade(config, "head")
        engine.dispose()
