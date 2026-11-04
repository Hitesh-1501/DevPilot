"""One-shot acceptance for the Day 15 B.2 migration on a disposable database."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

from app.core.config import settings

DATABASE_NAME = os.environ.get("B2_MIGRATION_DATABASE", "")
if not DATABASE_NAME.endswith("_test") or DATABASE_NAME in {"devpilot_db", "devpilot_test"}:
    raise SystemExit("B2_MIGRATION_DATABASE must name a dedicated *_test database")

url = make_url(settings.DATABASE_URL).set(database=DATABASE_NAME)
os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
settings.DATABASE_URL = os.environ["DATABASE_URL"]
config = Config(str(root / "alembic.ini"))
config.set_main_option("script_location", str(root / "alembic"))
engine = create_engine(url.set(drivername="postgresql+psycopg"))

ids = {name: uuid.uuid4() for name in ("user", "account", "repository", "issue", "analysis", "plan", "run")}


def fixture() -> None:
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO users (id,email,username) VALUES (:id,:email,:username)"), {
            "id": ids["user"], "email": "b2-migration@example.test", "username": "b2_migration",
        })
        connection.execute(text("INSERT INTO github_accounts (id,user_id,github_id,github_username,granted_scopes,connection_status) VALUES (:id,:user_id,991501,'b2-migration','[]'::jsonb,'identity_only')"), {"id": ids["account"], "user_id": ids["user"]})
        connection.execute(text("INSERT INTO repositories (id,github_account_id,github_id,name,full_name,owner,visibility,default_branch,html_url,availability_status) VALUES (:id,:account,991502,'repo','b2/repo','b2','public','main','https://example.test/b2/repo','available')"), {"id": ids["repository"], "account": ids["account"]})
        connection.execute(text("INSERT INTO issues (id,repository_id,github_id,number,title,state,html_url,labels,comments_count) VALUES (:id,:repo,991503,1,'Lifecycle fixture','open','https://example.test/issue','[]'::jsonb,0)"), {"id": ids["issue"], "repo": ids["repository"]})
        connection.execute(text("INSERT INTO issue_analyses (id,issue_id,status,model_used,affected_areas,recommendations,source_branch,source_revision) VALUES (:id,:issue,'completed','fixture','[]'::jsonb,'[]'::jsonb,'main',:sha)"), {"id": ids["analysis"], "issue": ids["issue"], "sha": "a" * 40})
        connection.execute(text("INSERT INTO engineering_plans (id,issue_id,analysis_id,status,approval_status,model_used,tasks,testing_strategy,source_branch,source_revision) VALUES (:id,:issue,:analysis,'completed','approved','fixture','[]'::jsonb,'[]'::jsonb,'main',:sha)"), {"id": ids["plan"], "issue": ids["issue"], "analysis": ids["analysis"], "sha": "a" * 40})
        connection.execute(text("INSERT INTO workflow_runs (id,repository_id,issue_id,plan_id,status,stage_status,tasks,context,errors) VALUES (:id,:repo,:issue,:plan,'completed','{}'::jsonb,'[]'::jsonb,CAST(:context AS jsonb),'[]'::jsonb)"), {"id": ids["run"], "repo": ids["repository"], "issue": ids["issue"], "plan": ids["plan"], "context": '{\"legacy\":true}'})


def preserved() -> bool:
    with engine.connect() as connection:
        return connection.execute(text("SELECT status='completed' AND context->>'legacy'='true' FROM workflow_runs WHERE id=:id"), {"id": ids["run"]}).scalar_one()


command.upgrade(config, "f3a4b5c6d7e8")
fixture()
assert preserved()
command.upgrade(config, "a4b5c6d7e8f9")
inspector = inspect(engine)
columns = {item["name"]: item for item in inspector.get_columns("workflow_runs")}
expected = {"lifecycle_phase", "coding_status", "downstream_status", "publication_status", "coding_completed_at", "downstream_completed_at", "publication_completed_at"}
assert expected <= columns.keys() and all(columns[name]["nullable"] for name in expected)
assert inspector.has_table("workflow_execution_attempts")
foreign_keys = inspector.get_foreign_keys("workflow_execution_attempts")
assert any(
    item["referred_table"] == "workflow_runs"
    and item["constrained_columns"] == ["run_id"]
    and item.get("options", {}).get("ondelete") == "CASCADE"
    for item in foreign_keys
)
unique_names = {item["name"] for item in inspector.get_unique_constraints("workflow_execution_attempts")}
assert {"uq_workflow_active_attempt", "uq_workflow_attempt_request"} <= unique_names
index_names = {item["name"] for item in inspector.get_indexes("workflow_execution_attempts")}
assert "ix_workflow_execution_attempts_run_id" in index_names
assert preserved()
command.downgrade(config, "f3a4b5c6d7e8")
inspector = inspect(engine)
assert not expected & {item["name"] for item in inspector.get_columns("workflow_runs")}
assert not inspector.has_table("workflow_execution_attempts")
assert preserved()
command.upgrade(config, "head")
assert preserved()
with engine.connect() as connection:
    assert connection.execute(text("SELECT count(*) FROM alembic_version")).scalar_one() == 1
    head = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
assert head == "a4b5c6d7e8f9"
print("PASS: upgrade/downgrade/re-upgrade preserved the legacy workflow fixture and one Alembic head")
