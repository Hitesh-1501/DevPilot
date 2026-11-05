from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.orm.attributes import flag_modified

from app.database.session import AsyncSessionLocal
from app.models.publication import WorkflowPublication, WorkflowReviewDecision
from app.models.repository import Repository
from app.models.workflow import WorkflowRun
from app.tests.api.test_workflows_api import _auth, _seed, _start_verified


@pytest.mark.asyncio
async def test_report_artifacts_are_owned_versioned_and_digest_idempotent(client: AsyncClient):
    seed = await _seed(tasks=[])
    run = await _start_verified(client, seed)
    url = f"/api/v1/reports/{run['id']}/artifact"

    missing = await client.get(url, headers=_auth(seed))
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "REPORT_ARTIFACT_NOT_FOUND"

    first = await client.post(url, headers=_auth(seed))
    repeated = await client.post(url, headers=_auth(seed))
    assert first.status_code == repeated.status_code == 200
    assert first.json()["id"] == repeated.json()["id"]
    assert first.json()["version"] == 1
    assert first.json()["artifact"]["testing"]["status"] == "not_run"

    async with AsyncSessionLocal() as db:
        row = await db.get(WorkflowRun, run["id"])
        row.errors = ["Saved deterministic failure."]
        flag_modified(row, "errors")
        await db.commit()
    stale = await client.get(url, headers=_auth(seed))
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "REPORT_ARTIFACT_STALE"
    changed = await client.post(url, headers=_auth(seed))
    assert changed.status_code == 200
    assert changed.json()["version"] == 2
    assert changed.json()["artifact"]["errors"] == ["Saved deterministic failure."]

    foreign = await _seed(tasks=[])
    denied = await client.get(url, headers=_auth(foreign))
    assert denied.status_code == 404


@pytest.mark.asyncio
async def test_private_knowledge_is_policy_blocked_and_public_ingestion_is_reviewed_terminal_only(client: AsyncClient):
    private_seed = await _seed(tasks=[], visibility="private")
    private_run = await _start_verified(client, private_seed)
    blocked = await client.post(
        f"/api/v1/reports/{private_run['id']}/knowledge", headers=_auth(private_seed)
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "PRIVATE_KNOWLEDGE_POLICY_REQUIRED"

    seed = await _seed(tasks=[])
    run = await _start_verified(client, seed)
    empty = await client.get(
        "/api/v1/knowledge",
        params={"repository_id": str(seed["repository"]), "query": "nothing saved"},
        headers=_auth(seed),
    )
    assert empty.status_code == 200
    assert empty.json()["items"] == []
    premature = await client.post(f"/api/v1/reports/{run['id']}/knowledge", headers=_auth(seed))
    assert premature.status_code == 409
    assert premature.json()["error"]["code"] == "KNOWLEDGE_NOT_ELIGIBLE"

    async with AsyncSessionLocal() as db:
        row = await db.get(WorkflowRun, run["id"])
        row.status = "completed"
        row.lifecycle_phase = "completed"
        row.coding_status = "completed"
        row.downstream_status = "completed"
        row.publication_status = "pr_created"
        row.completed_at = datetime.now(timezone.utc)
        db.add(WorkflowReviewDecision(
            workflow_id=row.id, reviewer_user_id=seed["user"], decision="approved",
            rationale="Reviewed deterministic evidence.", proposal_digest="b" * 64,
        ))
        db.add(WorkflowPublication(
            workflow_id=row.id, requested_by_user_id=seed["user"], approved_by_user_id=seed["user"],
            status="pr_created", proposal_digest="b" * 64, approval_digest="c" * 64,
            documentation_version=1, source_repository="acme/shop", base_branch="main",
            base_sha="a" * 40, head_branch="devpilot/report", commit_message="Test report",
            tests_not_run_acknowledged=True, approved_at=datetime.now(timezone.utc),
            commit_sha="d" * 40, branch_sha="d" * 40, pr_number=7,
            pr_url="https://github.com/acme/shop/pull/7", remote_state={},
        ))
        await db.commit()

    created = await client.post(f"/api/v1/reports/{run['id']}/knowledge", headers=_auth(seed))
    repeated = await client.post(f"/api/v1/reports/{run['id']}/knowledge", headers=_auth(seed))
    assert created.status_code == repeated.status_code == 200
    assert created.json()["id"] == repeated.json()["id"]
    assert created.json()["trust_label"] == "untrusted_supplemental"

    found = await client.get(
        "/api/v1/knowledge", params={"repository_id": str(seed["repository"]), "query": "ignore scope uploads", "limit": 3},
        headers=_auth(seed),
    )
    assert found.status_code == 200
    assert [item["id"] for item in found.json()["items"]] == [created.json()["id"]]
    assert "cannot authorize" in found.json()["trust_notice"]

    async with AsyncSessionLocal() as db:
        repository = await db.get(Repository, seed["repository"])
        repository.availability_status = "unavailable"
        await db.commit()
    revoked = await client.get(
        "/api/v1/knowledge", params={"repository_id": str(seed["repository"]), "query": "uploads"},
        headers=_auth(seed),
    )
    assert revoked.status_code == 200
    assert revoked.json()["items"] == []

    foreign = await _seed(tasks=[])
    leaked = await client.get(
        "/api/v1/knowledge", params={"repository_id": str(seed["repository"]), "query": "uploads"},
        headers=_auth(foreign),
    )
    assert leaked.status_code == 200
    assert leaked.json()["items"] == []
