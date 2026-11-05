from __future__ import annotations

import asyncio
import base64
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.tests.api.test_workflows_api import (
    CodingLLM,
    FIRST_PROPOSAL,
    PostChangeLLM,
    TASKS,
    _auth,
    _execution_patches,
    _seed,
    _start_verified,
)
from app.tests.ai.workflow.helpers import AUTH_FORM, FILES
from app.database.session import AsyncSessionLocal
from app.models.publication import WorkflowPublication
from app.models.workflow import WorkflowEvent, WorkflowRun
from github.utils.exceptions import GitHubConnectionError, GitHubNotFoundError, GitHubPermissionError


async def _completed_post_change(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert completed.status_code == 200
    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        validated = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert validated.status_code == 200
    return seed, validated.json()


async def _completed_mixed_post_change(client: AsyncClient):
    seed = await _seed(tasks=[
        {**TASKS[0], "title": "Review existing codebase and layout structure"},
        {**TASKS[1], "title": "Update login form behavior"},
    ])
    run = await _start_verified(client, seed)
    inspection_patches = _execution_patches(CodingLLM())
    with inspection_patches[0], inspection_patches[1], inspection_patches[2], inspection_patches[3]:
        inspection = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert inspection.status_code == 200, inspection.text
    reviewed = await client.post(
        f"/api/v1/workflows/{run['id']}/tasks/T1/review-findings", headers=_auth(seed)
    )
    assert reviewed.status_code == 200, reviewed.text
    coding_patches = _execution_patches(CodingLLM(task_id="T2", new_content=FIRST_PROPOSAL))
    with coding_patches[0], coding_patches[1], coding_patches[2], coding_patches[3]:
        coded = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed)
        )
    assert coded.status_code == 200, coded.text
    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        validated = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert validated.status_code == 200, validated.text
    return seed, validated.json()


def _draft(version=None):
    return {
        "expected_version": version,
        "pr_title": "Guard authentication handling",
        "pr_description": "## Summary\nGuard authentication without claiming tests passed.",
        "changelog": "Guard authentication handling.",
        "implementation_notes": "Validated proposal only.",
        "testing_summary": "Recommended tests were not run.",
        "review_summary": "AI review is advisory.",
        "known_limitations": "No isolated test runner was available.",
    }


class DeterministicGitHub:
    def __init__(self, wait_started=None, wait_release=None):
        self.head = None
        self.commit_sha = "c" * 40
        self.pr = None
        self.mutations = []
        self.wait_started = wait_started
        self.wait_release = wait_release

    async def close(self):
        return None

    async def get(self, endpoint, *, params=None):
        if endpoint == "/repos/acme/shop":
            return {"default_branch": "main", "permissions": {"push": True}}
        if endpoint.endswith("/git/ref/heads/main"):
            return {"object": {"sha": "a" * 40}}
        if endpoint.endswith("/git/commits/" + "a" * 40):
            return {"sha": "a" * 40, "tree": {"sha": "e" * 40}}
        if endpoint.endswith("/git/commits/" + "c" * 40):
            return {
                "sha": "c" * 40, "message": "Guard authentication handling",
                "tree": {"sha": "d" * 40}, "parents": [{"sha": "a" * 40}],
            }
        if "/branches/devpilot%2Fissue-5-publication" in endpoint:
            if self.head is None:
                raise GitHubNotFoundError("missing", status_code=404)
            return {"protected": False, "commit": {"sha": self.head}}
        if endpoint.endswith("/pulls"):
            return [self.pr] if self.pr else []
        if "/compare/" in endpoint:
            return {"files": [{"filename": AUTH_FORM}]}
        if "/contents/" in endpoint:
            return {
                "encoding": "base64",
                "content": base64.b64encode(
                    FIRST_PROPOSAL.encode()
                ).decode(),
            }
        raise AssertionError((endpoint, params))

    async def post(self, endpoint, *, json=None, params=None):
        self.mutations.append(("POST", endpoint))
        if endpoint.endswith("/git/blobs"):
            if self.wait_started:
                self.wait_started.set()
            if self.wait_release:
                await self.wait_release.wait()
            return {"sha": "b" * 40}
        if endpoint.endswith("/git/trees"):
            return {"sha": "d" * 40}
        if endpoint.endswith("/git/commits"):
            return {"sha": self.commit_sha}
        if endpoint.endswith("/git/refs"):
            self.head = json["sha"]
            return {"object": {"sha": self.head}}
        if endpoint.endswith("/pulls"):
            self.pr = {
                "number": 42, "html_url": "https://github.com/acme/shop/pull/42",
                "head": {"sha": self.head}, "base": {"ref": "main"},
            }
            return self.pr
        raise AssertionError((endpoint, json, params))

    async def patch(self, endpoint, *, json=None, params=None):
        self.mutations.append(("PATCH", endpoint))
        self.head = json["sha"]
        return {"object": {"sha": self.head}}


class UncertainGitHub(DeterministicGitHub):
    async def post(self, endpoint, *, json=None, params=None):
        if endpoint.endswith("/git/blobs"):
            self.mutations.append(("POST", endpoint))
            raise GitHubConnectionError("response lost")
        return await super().post(endpoint, json=json, params=params)


class PullRequestFailureGitHub(DeterministicGitHub):
    async def post(self, endpoint, *, json=None, params=None):
        if endpoint.endswith("/pulls"):
            self.mutations.append(("POST", endpoint))
            raise GitHubPermissionError("PR permission denied", status_code=403)
        return await super().post(endpoint, json=json, params=params)


class PermissionDeniedGitHub(DeterministicGitHub):
    async def get(self, endpoint, *, params=None):
        if endpoint == "/repos/acme/shop":
            return {"default_branch": "main", "permissions": {"push": False}}
        return await super().get(endpoint, params=params)


class ExistingPublicationBranchGitHub(DeterministicGitHub):
    def __init__(self):
        super().__init__()
        self.head = "f" * 40


@pytest.mark.asyncio
async def test_review_and_documentation_are_owned_versioned_and_refresh_safe(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    initial = await client.get(url, headers=_auth(seed))
    assert initial.status_code == 200
    assert initial.json()["testing_status"] == "not_run"
    assert initial.json()["ready"] is False

    review = await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The bounded proposal matches the approved task."},
        headers=_auth(seed),
    )
    assert review.status_code == 200
    saved = await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    assert saved.status_code == 200
    assert saved.json()["documentation"]["version"] == 1
    assert saved.json()["ready"] is True

    stale = await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    assert stale.status_code == 409
    updated = await client.put(f"{url}/documentation", json=_draft(1), headers=_auth(seed))
    assert updated.status_code == 200
    assert updated.json()["documentation"]["version"] == 2

    stranger = await _seed()
    forbidden = await client.get(url, headers=_auth(stranger))
    assert forbidden.status_code == 403


@pytest.mark.asyncio
async def test_publication_activity_events_are_sanitized_and_idempotent(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    payload = {
        "decision": "approved",
        "rationale": "The exact bounded proposal and saved evidence are acceptable.",
    }
    first = await client.put(f"{url}/review", json=payload, headers=_auth(seed))
    replay = await client.put(f"{url}/review", json=payload, headers=_auth(seed))
    assert first.status_code == replay.status_code == 200

    async with AsyncSessionLocal() as db:
        review_events = list((await db.scalars(
            select(WorkflowEvent).where(
                WorkflowEvent.run_id == run["id"],
                WorkflowEvent.stage == "publication",
                WorkflowEvent.data["publication_status"].astext == "review_pending",
            )
        )).all())
    assert len(review_events) == 1
    assert review_events[0].message == "Human review decision saved for the bound proposal."
    assert "rationale" not in review_events[0].data


@pytest.mark.asyncio
async def test_mixed_reviewed_inspection_and_code_workflow_is_publication_ready(client: AsyncClient):
    seed, run = await _completed_mixed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"

    initial = await client.get(url, headers=_auth(seed))
    assert initial.status_code == 200
    assert initial.json()["proposal_digest"]
    assert initial.json()["changed_files"] == [AUTH_FORM]

    review = await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The code and exact reviewed inspection evidence are accepted."},
        headers=_auth(seed),
    )
    draft = await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    assert review.status_code == draft.status_code == 200
    assert draft.json()["ready"] is True

    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare",
            json={"commit_message": "Guard authentication handling"},
            headers=_auth(seed),
        )
    assert prepared.status_code == 200, prepared.text
    assert github.mutations == []


@pytest.mark.asyncio
async def test_inspection_only_workflow_cannot_be_published(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0], "title": "Review existing codebase and layout structure"}])
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        inspected = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert inspected.status_code == 200
    reviewed = await client.post(
        f"/api/v1/workflows/{run['id']}/tasks/T1/review-findings", headers=_auth(seed)
    )
    assert reviewed.status_code == 200

    lifecycle = await client.get(
        f"/api/v1/workflows/{run['id']}/publication", headers=_auth(seed)
    )
    assert lifecycle.status_code == 200
    assert lifecycle.json()["proposal_digest"] is None
    assert lifecycle.json()["changed_files"] == []
    assert "at least one validated code proposal" in " ".join(lifecycle.json()["blockers"]).lower()


@pytest.mark.asyncio
async def test_changed_reviewed_inspection_invalidates_saved_review_and_approval(client: AsyncClient):
    seed, run = await _completed_mixed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact mixed-workflow evidence is accepted."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare",
            json={"commit_message": "Guard authentication handling"},
            headers=_auth(seed),
        )
    assert prepared.status_code == 200
    old_proposal_digest = prepared.json()["proposal_digest"]
    approval_digest = prepared.json()["publication"]["approval_digest"]

    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(item) for item in stored.tasks]
        artifact = dict(tasks[0]["findings_artifact"])
        findings = [dict(item) for item in artifact["findings"]]
        findings[0]["observation"] = findings[0]["observation"] + " Changed after review."
        artifact["findings"] = findings
        tasks[0]["findings_artifact"] = artifact
        stored.tasks = tasks
        flag_modified(stored, "tasks")
        await db.commit()

    lifecycle = await client.get(url, headers=_auth(seed))
    assert lifecycle.status_code == 200
    assert lifecycle.json()["proposal_digest"] != old_proposal_digest
    assert lifecycle.json()["ready"] is False
    assert "stale" in " ".join(lifecycle.json()["blockers"]).lower()
    stale = await client.post(
        f"{url}/approve",
        json={"approval_digest": approval_digest, "acknowledge_tests_not_run": True},
        headers=_auth(seed),
    )
    assert stale.status_code == 409


@pytest.mark.asyncio
async def test_foreign_inspection_binding_is_rejected(client: AsyncClient):
    seed, run = await _completed_mixed_post_change(client)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(item) for item in stored.tasks]
        artifact = dict(tasks[0]["findings_artifact"])
        artifact["plan_id"] = str(uuid4())
        tasks[0]["findings_artifact"] = artifact
        stored.tasks = tasks
        flag_modified(stored, "tasks")
        await db.commit()

    lifecycle = await client.get(
        f"/api/v1/workflows/{run['id']}/publication", headers=_auth(seed)
    )
    assert lifecycle.status_code == 200
    assert lifecycle.json()["proposal_digest"] is None
    assert "does not match this task, plan" in " ".join(lifecycle.json()["blockers"]).lower()


@pytest.mark.asyncio
async def test_unreviewed_inspection_artifact_is_rejected_even_on_completed_task(client: AsyncClient):
    seed, run = await _completed_mixed_post_change(client)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(item) for item in stored.tasks]
        artifact = dict(tasks[0]["findings_artifact"])
        artifact["status"] = "review_required"
        artifact["reviewed_at"] = None
        tasks[0]["findings_artifact"] = artifact
        stored.tasks = tasks
        flag_modified(stored, "tasks")
        await db.commit()

    lifecycle = await client.get(
        f"/api/v1/workflows/{run['id']}/publication", headers=_auth(seed)
    )
    assert lifecycle.status_code == 200
    assert lifecycle.json()["proposal_digest"] is None
    assert "explicitly reviewed findings" in " ".join(lifecycle.json()["blockers"]).lower()


@pytest.mark.asyncio
async def test_stale_inspection_source_revision_is_rejected(client: AsyncClient):
    seed, run = await _completed_mixed_post_change(client)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(item) for item in stored.tasks]
        artifact = dict(tasks[0]["findings_artifact"])
        artifact["source_revision"] = "b" * 40
        tasks[0]["findings_artifact"] = artifact
        stored.tasks = tasks
        flag_modified(stored, "tasks")
        await db.commit()

    lifecycle = await client.get(
        f"/api/v1/workflows/{run['id']}/publication", headers=_auth(seed)
    )
    assert lifecycle.status_code == 200
    assert lifecycle.json()["proposal_digest"] is None
    assert "pinned source revision" in " ".join(lifecycle.json()["blockers"]).lower()


@pytest.mark.asyncio
async def test_publication_requires_bound_approval_and_not_run_acknowledgement(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
    assert prepared.status_code == 200
    publication = prepared.json()["publication"]
    assert publication["status"] == "awaiting_approval"
    assert github.mutations == []

    mismatch = await client.post(
        f"{url}/approve", json={"approval_digest": "0" * 64, "acknowledge_tests_not_run": True}, headers=_auth(seed)
    )
    assert mismatch.status_code == 409
    no_ack = await client.post(
        f"{url}/approve",
        json={"approval_digest": publication["approval_digest"], "acknowledge_tests_not_run": False},
        headers=_auth(seed),
    )
    assert no_ack.status_code == 400
    approved = await client.post(
        f"{url}/approve",
        json={"approval_digest": publication["approval_digest"], "acknowledge_tests_not_run": True},
        headers=_auth(seed),
    )
    assert approved.status_code == 200
    assert approved.json()["publication"]["status"] == "approved"


@pytest.mark.asyncio
async def test_changes_requested_blocks_publication_preparation(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    review = await client.put(
        f"{url}/review",
        json={"decision": "changes_requested", "rationale": "Add the missing regression evidence before publication."},
        headers=_auth(seed),
    )
    assert review.status_code == 200
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    blocked = await client.post(
        f"{url}/prepare", json={"commit_message": "Must not publish"}, headers=_auth(seed)
    )
    assert blocked.status_code == 400
    assert "human reviewer" in blocked.text.lower()


@pytest.mark.asyncio
async def test_failed_testing_evidence_blocks_publication_preparation(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        context = dict(stored.context)
        post_change = dict(context["post_change"])
        testing = dict(post_change["testing"])
        testing.update({
            "status": "failed",
            "regression_status": "failed",
            "summary": "The isolated regression command failed.",
        })
        post_change["testing"] = testing
        context["post_change"] = post_change
        stored.context = context
        flag_modified(stored, "context")
        await db.commit()

    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The proposal was reviewed; failed tests still block publication."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    lifecycle = await client.get(url, headers=_auth(seed))
    assert lifecycle.status_code == 200
    assert lifecycle.json()["testing_status"] == "failed"
    assert lifecycle.json()["ready"] is False
    assert "Failed tests block publication." in lifecycle.json()["blockers"]

    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        blocked = await client.post(
            f"{url}/prepare", json={"commit_message": "Must remain local"}, headers=_auth(seed)
        )
    assert blocked.status_code == 400
    assert github.mutations == []


@pytest.mark.asyncio
async def test_publication_permission_denial_is_safe_and_session_expiry_makes_no_remote_call(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))

    denied_github = PermissionDeniedGitHub()
    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client",
        return_value=denied_github,
    ):
        denied = await client.post(
            f"{url}/prepare",
            json={"commit_message": "Must remain local"},
            headers=_auth(seed),
        )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "GITHUB_REPOSITORY_WRITE_DENIED"
    assert "organization policy" in denied.text.lower()
    assert denied_github.mutations == []

    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client"
    ) as create_client:
        expired = await client.post(
            f"{url}/execute",
            json={"approval_digest": "0" * 64},
        )
    assert expired.status_code == 401
    create_client.assert_not_called()


@pytest.mark.asyncio
async def test_remote_branch_collision_is_checked_only_at_publication_boundary(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))

    github = ExistingPublicationBranchGitHub()
    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client",
        return_value=github,
    ):
        blocked = await client.post(
            f"{url}/prepare",
            json={"commit_message": "Must remain local"},
            headers=_auth(seed),
        )

    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "GITHUB_PUBLICATION_VALIDATION_FAILED"
    assert "review the saved state" in blocked.text.lower()
    assert github.mutations == []


@pytest.mark.asyncio
async def test_review_change_invalidates_prepared_approval_binding(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The first exact review accepts this proposal."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
    digest = prepared.json()["publication"]["approval_digest"]
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "A revised human rationale requires a new bound approval."},
        headers=_auth(seed),
    )
    stale = await client.post(
        f"{url}/approve", json={"approval_digest": digest, "acknowledge_tests_not_run": True}, headers=_auth(seed)
    )
    assert stale.status_code == 409
    assert "review" in stale.text.lower()


@pytest.mark.asyncio
async def test_expired_approval_is_persisted_and_cannot_publish(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
        publication = prepared.json()["publication"]
        await client.post(
            f"{url}/approve",
            json={"approval_digest": publication["approval_digest"], "acknowledge_tests_not_run": True},
            headers=_auth(seed),
        )
        async with AsyncSessionLocal() as db:
            stored = await db.get(WorkflowPublication, publication["id"])
            stored.approved_at = datetime.now(timezone.utc) - timedelta(hours=1)
            await db.commit()
        expired = await client.post(
            f"{url}/execute", json={"approval_digest": publication["approval_digest"]}, headers=_auth(seed)
        )
    assert expired.status_code == 409
    refreshed = await client.get(url, headers=_auth(seed))
    assert refreshed.json()["publication"]["status"] == "approval_expired"
    assert github.mutations == []


@pytest.mark.asyncio
async def test_deterministic_publication_commits_branch_and_pr_idempotently(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
        digest = prepared.json()["publication"]["approval_digest"]
        approved = await client.post(
            f"{url}/approve", json={"approval_digest": digest, "acknowledge_tests_not_run": True}, headers=_auth(seed)
        )
        assert approved.status_code == 200
        published = await client.post(
            f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed)
        )
        repeated = await client.post(
            f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed)
        )
    assert published.status_code == 200
    result = published.json()["publication"]
    assert result["status"] == "pr_created"
    assert result["commit_sha"] == "c" * 40
    assert result["pr_url"] == "https://github.com/acme/shop/pull/42"
    assert repeated.status_code == 200
    assert repeated.json()["publication"]["pr_number"] == 42
    assert sum(1 for method, endpoint in github.mutations if method == "POST" and endpoint.endswith("/pulls")) == 1
    completed_run = await client.get(
        f"/api/v1/workflows/{run['id']}", headers=_auth(seed)
    )
    assert completed_run.json()["status"] == "completed"
    assert completed_run.json()["publication_status"] == "published"
    assert completed_run.json()["completed_at"] is not None


@pytest.mark.asyncio
async def test_concurrent_publication_allows_only_one_remote_writer(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    started, release = asyncio.Event(), asyncio.Event()
    github = DeterministicGitHub(started, release)
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
        digest = prepared.json()["publication"]["approval_digest"]
        await client.post(
            f"{url}/approve", json={"approval_digest": digest, "acknowledge_tests_not_run": True}, headers=_auth(seed)
        )
        first = asyncio.create_task(client.post(
            f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed)
        ))
        await asyncio.wait_for(started.wait(), timeout=5)
        second = await client.post(
            f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed)
        )
        release.set()
        first_result = await asyncio.wait_for(first, timeout=10)
    assert first_result.status_code == 200
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_uncertain_remote_mutation_is_persisted_and_not_blindly_retried(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = UncertainGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
        digest = prepared.json()["publication"]["approval_digest"]
        await client.post(
            f"{url}/approve", json={"approval_digest": digest, "acknowledge_tests_not_run": True}, headers=_auth(seed)
        )
        uncertain = await client.post(
            f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed)
        )
        retry = await client.post(
            f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed)
        )
    assert uncertain.status_code == 200
    assert uncertain.json()["publication"]["status"] == "needs_reconciliation"
    assert retry.status_code == 409
    assert len(github.mutations) == 1


@pytest.mark.asyncio
async def test_pr_failure_preserves_verified_commit_for_pr_only_retry(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = PullRequestFailureGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
        digest = prepared.json()["publication"]["approval_digest"]
        await client.post(
            f"{url}/approve", json={"approval_digest": digest, "acknowledge_tests_not_run": True}, headers=_auth(seed)
        )
        first = await client.post(f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed))
        second = await client.post(f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed))
    assert first.status_code == 200
    assert first.json()["publication"]["status"] == "changes_committed"
    assert first.json()["publication"]["commit_sha"] == "c" * 40
    assert second.status_code == 200
    assert sum(1 for _, endpoint in github.mutations if endpoint.endswith("/git/commits")) == 1
    assert sum(1 for _, endpoint in github.mutations if endpoint.endswith("/pulls")) == 2
    locked_review = await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "This must not replace the review bound to remote state."},
        headers=_auth(seed),
    )
    locked_draft = await client.put(
        f"{url}/documentation", json=_draft(1), headers=_auth(seed)
    )
    assert locked_review.status_code == 409
    assert locked_draft.status_code == 409


@pytest.mark.asyncio
async def test_interrupted_publication_reconciles_verified_commit_without_remote_writes(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
        publication = prepared.json()["publication"]
        digest = publication["approval_digest"]
        await client.post(
            f"{url}/approve", json={"approval_digest": digest, "acknowledge_tests_not_run": True},
            headers=_auth(seed),
        )
        async with AsyncSessionLocal() as db:
            stored = await db.get(WorkflowPublication, publication["id"])
            stored.status = "publishing"
            await db.commit()
        github.head = "c" * 40
        reconciled = await client.post(
            f"{url}/reconcile", json={"approval_digest": digest}, headers=_auth(seed)
        )
    assert reconciled.status_code == 200
    assert reconciled.json()["publication"]["status"] == "changes_committed"
    assert reconciled.json()["publication"]["commit_sha"] == "c" * 40
    assert github.mutations == []

    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowPublication, publication["id"])
        stored.approved_at = datetime.now(timezone.utc) - timedelta(hours=1)
        await db.commit()
    expired = await client.post(
        f"{url}/execute", json={"approval_digest": digest}, headers=_auth(seed)
    )
    assert expired.status_code == 409
    persisted = await client.get(url, headers=_auth(seed))
    assert persisted.json()["publication"]["status"] == "changes_committed"
    assert persisted.json()["publication"]["error_code"] == "PUBLICATION_REAPPROVAL_REQUIRED"
    renewed = await client.post(
        f"{url}/approve",
        json={"approval_digest": digest, "acknowledge_tests_not_run": True}, headers=_auth(seed),
    )
    assert renewed.status_code == 200
    assert renewed.json()["publication"]["status"] == "changes_committed"
    assert renewed.json()["publication"]["error_code"] is None


@pytest.mark.asyncio
async def test_reconciliation_records_exact_existing_pr_and_rejects_wrong_owner(client: AsyncClient):
    seed, run = await _completed_post_change(client)
    url = f"/api/v1/workflows/{run['id']}/publication"
    await client.put(
        f"{url}/review",
        json={"decision": "approved", "rationale": "The exact validated proposal is acceptable."},
        headers=_auth(seed),
    )
    await client.put(f"{url}/documentation", json=_draft(), headers=_auth(seed))
    github = DeterministicGitHub()
    with patch("app.services.publication_service.GitHubAccountClientService.create_client", return_value=github):
        prepared = await client.post(
            f"{url}/prepare", json={"commit_message": "Guard authentication handling"}, headers=_auth(seed)
        )
        publication = prepared.json()["publication"]
        digest = publication["approval_digest"]
        async with AsyncSessionLocal() as db:
            stored = await db.get(WorkflowPublication, publication["id"])
            stored.status = "needs_reconciliation"
            await db.commit()
        github.head = "c" * 40
        github.pr = {
            "number": 42, "html_url": "https://github.com/acme/shop/pull/42",
            "head": {"sha": github.head}, "base": {"ref": "main"},
        }
        stranger = await _seed()
        forbidden = await client.post(
            f"{url}/reconcile", json={"approval_digest": digest}, headers=_auth(stranger)
        )
        reconciled = await client.post(
            f"{url}/reconcile", json={"approval_digest": digest}, headers=_auth(seed)
        )
    assert forbidden.status_code == 403
    assert reconciled.status_code == 200
    assert reconciled.json()["publication"]["status"] == "pr_created"
    assert reconciled.json()["publication"]["pr_number"] == 42
    assert github.mutations == []

