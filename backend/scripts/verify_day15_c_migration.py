"""Round-trip Day 15 Batch C migration on an explicitly named disposable DB."""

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

database_name = os.environ.get("C_MIGRATION_DATABASE", "")
if not database_name.endswith("_test") or database_name in {"devpilot_db", "devpilot_test"}:
    raise SystemExit("C_MIGRATION_DATABASE must name a dedicated *_test database")

url = make_url(settings.DATABASE_URL).set(database=database_name)
os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
settings.DATABASE_URL = os.environ["DATABASE_URL"]
config = Config(str(root / "alembic.ini"))
config.set_main_option("script_location", str(root / "alembic"))
engine = create_engine(url.set(drivername="postgresql+psycopg"))
ids = {name: uuid.uuid4() for name in ("user", "account", "repository", "issue", "analysis", "plan", "run", "event")}


def insert_legacy_fixture() -> None:
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO users (id,email,username) VALUES (:id,'c-migration@example.test','c_migration')"), {"id": ids["user"]})
        connection.execute(text("INSERT INTO github_accounts (id,user_id,github_id,github_username,granted_scopes,connection_status) VALUES (:id,:user_id,992501,'c-migration','[]'::jsonb,'identity_only')"), {"id": ids["account"], "user_id": ids["user"]})
        connection.execute(text("INSERT INTO repositories (id,github_account_id,github_id,name,full_name,owner,visibility,default_branch,html_url,availability_status) VALUES (:id,:account,992502,'repo','c/repo','c','public','main','https://example.test/c/repo','available')"), {"id": ids["repository"], "account": ids["account"]})
        connection.execute(text("INSERT INTO issues (id,repository_id,github_id,number,title,state,html_url,labels,comments_count) VALUES (:id,:repo,992503,1,'Orchestration fixture','open','https://example.test/issue','[]'::jsonb,0)"), {"id": ids["issue"], "repo": ids["repository"]})
        connection.execute(text("INSERT INTO issue_analyses (id,issue_id,status,model_used,affected_areas,recommendations,source_branch,source_revision) VALUES (:id,:issue,'completed','fixture','[]'::jsonb,'[]'::jsonb,'main',:sha)"), {"id": ids["analysis"], "issue": ids["issue"], "sha": "a" * 40})
        connection.execute(text("INSERT INTO engineering_plans (id,issue_id,analysis_id,status,approval_status,model_used,tasks,testing_strategy,source_branch,source_revision) VALUES (:id,:issue,:analysis,'completed','approved','fixture','[]'::jsonb,'[]'::jsonb,'main',:sha)"), {"id": ids["plan"], "issue": ids["issue"], "analysis": ids["analysis"], "sha": "a" * 40})
        connection.execute(text("INSERT INTO workflow_runs (id,repository_id,issue_id,plan_id,status,stage_status,tasks,context,errors) VALUES (:id,:repo,:issue,:plan,'coding_complete','{}'::jsonb,'[]'::jsonb,CAST(:context AS jsonb),'[]'::jsonb)"), {"id": ids["run"], "repo": ids["repository"], "issue": ids["issue"], "plan": ids["plan"], "context": '{"legacy":true}'})
        connection.execute(text("INSERT INTO workflow_events (id,run_id,sequence,stage,agent,status,message,data) VALUES (:id,:run,1,'coding','Coding Agent','completed','Legacy event','{}'::jsonb)"), {"id": ids["event"], "run": ids["run"]})


def preserved() -> bool:
    with engine.connect() as connection:
        return bool(connection.execute(text("SELECT context->>'legacy'='true' FROM workflow_runs WHERE id=:id"), {"id": ids["run"]}).scalar_one())


command.upgrade(config, "a4b5c6d7e8f9")
insert_legacy_fixture()
assert preserved()
command.upgrade(config, "b5c6d7e8f9a0")
inspector = inspect(engine)
assert inspector.has_table("engineering_plan_decisions")
assert "event_key" in {column["name"] for column in inspector.get_columns("workflow_events")}
assert {"uq_engineering_plan_decision"} <= {item["name"] for item in inspector.get_unique_constraints("engineering_plan_decisions")}
assert {"uq_workflow_event_key"} <= {item["name"] for item in inspector.get_unique_constraints("workflow_events")}
assert preserved()
with engine.connect() as connection:
    assert connection.execute(text("SELECT event_key IS NULL FROM workflow_events WHERE id=:id"), {"id": ids["event"]}).scalar_one()
command.downgrade(config, "a4b5c6d7e8f9")
inspector = inspect(engine)
assert not inspector.has_table("engineering_plan_decisions")
assert "event_key" not in {column["name"] for column in inspector.get_columns("workflow_events")}
assert preserved()
command.upgrade(config, "head")
assert preserved()
with engine.connect() as connection:
    assert connection.execute(text("SELECT count(*) FROM alembic_version")).scalar_one() == 1
    assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "b5c6d7e8f9a0"
print("PASS: Batch C migration round trip preserved legacy plan, workflow and event evidence")
