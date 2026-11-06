from datetime import datetime, timezone
from unittest.mock import patch
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.orm.attributes import flag_modified

from app.database.session import AsyncSessionLocal
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.publication import (
    WorkflowDocumentationDraft,
    WorkflowPublication,
    WorkflowReviewDecision,
)
from app.models.repository import Repository
from app.models.workflow import WorkflowRun
from app.tests.api.test_workflows_api import _auth, _seed, _start_verified


async def _create_published_knowledge(client: AsyncClient, seed, run) -> dict:
    proposal_digest = "b" * 64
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
            rationale="Reviewed deterministic evidence.", proposal_digest=proposal_digest,
        ))
        db.add(WorkflowDocumentationDraft(
            workflow_id=row.id, repository_id=row.repository_id, issue_id=row.issue_id,
            plan_id=row.plan_id, proposal_digest=proposal_digest, version=1,
            pr_title="Validate unsafe upload paths",
            pr_description="Validate upload paths before processing.",
            changelog="Added bounded path validation.",
            implementation_notes="Validate every upload path before processing it.",
            testing_summary="Deterministic fixture evidence was reviewed.",
            review_summary="The exact proposal was approved.",
            known_limitations="Revalidate the solution against the current source revision.",
        ))
        db.add(WorkflowPublication(
            workflow_id=row.id, requested_by_user_id=seed["user"], approved_by_user_id=seed["user"],
            status="pr_created", proposal_digest=proposal_digest, approval_digest="c" * 64,
            documentation_version=1, source_repository="acme/shop", base_branch="main",
            base_sha="a" * 40, head_branch="devpilot/upload-validation",
            commit_message="Validate upload paths", tests_not_run_acknowledged=True,
            approved_at=datetime.now(timezone.utc), commit_sha="d" * 40,
            branch_sha="d" * 40, pr_number=11,
            pr_url="https://github.com/acme/shop/pull/11", remote_state={},
        ))
        await db.commit()
    response = await client.post(f"/api/v1/reports/{run['id']}/knowledge", headers=_auth(seed))
    assert response.status_code == 200
    return response.json()


async def _create_target_issue(seed, *, number: int, title: str, labels: list[str], with_analysis=True):
    async with AsyncSessionLocal() as db:
        issue = Issue(
            repository_id=seed["repository"], github_id=uuid4().int % 2_000_000_000,
            number=number, title=title, body="Current issue evidence.", state="open",
            html_url=f"https://github.com/acme/shop/issues/{number}", labels=labels,
        )
        db.add(issue)
        await db.flush()
        if with_analysis:
            db.add(IssueAnalysis(
                issue_id=issue.id, status="completed", model_used="deterministic",
                source_branch="main", source_revision="e" * 40,
                problem_summary="Current saved analysis.", possible_cause="Unknown.",
                severity="medium", affected_areas=[], recommendations=[],
                reusable_knowledge=[], confidence=0.6,
            ))
        await db.commit()
        return issue.id


@pytest.mark.asyncio
async def test_similar_issue_detection_and_explicit_no_gemini_selection(client: AsyncClient):
    seed = await _seed(tasks=[])
    run = await _start_verified(client, seed)
    knowledge = await _create_published_knowledge(client, seed, run)
    target_id = await _create_target_issue(
        seed, number=6, title="Uploads fail for unsafe paths", labels=["bug"]
    )

    url = f"/api/v1/github/repositories/{seed['repository']}/issues/6/similar-solutions"
    first = await client.get(url, params={"limit": 1}, headers=_auth(seed))
    repeated = await client.get(url, params={"limit": 1}, headers=_auth(seed))
    assert first.status_code == repeated.status_code == 200
    assert first.json() == repeated.json()
    assert first.json()["issue_id"] == str(target_id)
    assert len(first.json()["candidates"]) == 1
    candidate = first.json()["candidates"][0]
    assert candidate["knowledge_id"] == knowledge["id"]
    assert candidate["semantic_score"] >= 20
    assert candidate["source_alignment"] == "same_branch"
    assert candidate["score_explanations"]
    assert {item["kind"] for item in candidate["provenance"]} >= {
        "workflow_report_artifact", "issue", "source_snapshot", "human_review", "publication"
    }

    selection_url = f"/api/v1/github/repositories/{seed['repository']}/issues/6/reusable-context"
    with patch("app.services.issue_analysis_service.get_llm_client", side_effect=AssertionError("LLM must not run")):
        selection = await client.post(
            selection_url, json={"knowledge_ids": [knowledge["id"]]}, headers=_auth(seed)
        )
    assert selection.status_code == 200
    assert selection.json()["selected"][0]["knowledge_id"] == knowledge["id"]
    assert selection.json()["reusable_knowledge"][0]["trust_label"] == "untrusted_supplemental"
    assert selection.json()["context_characters"] <= 6000
    assert "does not start AI execution" in selection.json()["trust_notice"]

    duplicate = await client.post(
        selection_url, json={"knowledge_ids": [knowledge["id"], knowledge["id"]]}, headers=_auth(seed)
    )
    assert duplicate.status_code == 422
    assert duplicate.json()["error"]["code"] == "KNOWLEDGE_SELECTION_DUPLICATE"

    invalid = await client.post(
        selection_url, json={"knowledge_ids": [str(uuid4())]}, headers=_auth(seed)
    )
    assert invalid.status_code == 409
    assert invalid.json()["error"]["code"] == "KNOWLEDGE_SELECTION_INVALID"

    await _create_target_issue(
        seed, number=7, title="Invoice export timeout", labels=["billing"], with_analysis=False
    )
    no_match = await client.get(
        f"/api/v1/github/repositories/{seed['repository']}/issues/7/similar-solutions",
        headers=_auth(seed),
    )
    assert no_match.status_code == 200
    assert no_match.json()["candidates"] == []

    foreign = await _seed(tasks=[])
    denied = await client.get(url, headers=_auth(foreign))
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "REPOSITORY_ACCESS_DENIED"

    async with AsyncSessionLocal() as db:
        row = await db.get(WorkflowRun, run["id"])
        row.errors = ["Evidence changed after ingestion."]
        flag_modified(row, "errors")
        await db.commit()
    stale = await client.get(url, headers=_auth(seed))
    assert stale.status_code == 200
    assert stale.json()["candidates"] == []

    async with AsyncSessionLocal() as db:
        repository = await db.get(Repository, seed["repository"])
        repository.availability_status = "unavailable"
        await db.commit()
    revoked = await client.get(url, headers=_auth(seed))
    assert revoked.status_code == 409
    assert revoked.json()["error"]["code"] == "GITHUB_REPOSITORY_UNAVAILABLE"


@pytest.mark.asyncio
async def test_private_repository_similarity_remains_policy_blocked(client: AsyncClient):
    seed = await _seed(tasks=[], visibility="private")
    response = await client.get(
        f"/api/v1/github/repositories/{seed['repository']}/issues/5/similar-solutions",
        headers=_auth(seed),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PRIVATE_KNOWLEDGE_POLICY_REQUIRED"
