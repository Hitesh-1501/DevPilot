import asyncio
import base64
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.engineering_plan import EngineeringPlan
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.repository import Repository
from app.models.user import User
from app.models.workflow import WorkflowExecutionAttempt, WorkflowRun
from app.services.workflow_service import task_snapshot_digest
from app.tests.plan_fixtures import REVIEW_DETAILS
from ai.agents.coding_agent.schemas import CodeChangeResult
from ai.agents.post_change_schemas import (
    DocumentationAgentOutput,
    ReviewAgentOutput,
    TestCommandResult as CommandResult,
    TestingResult as AgentTestingResult,
)
from ai.agents.testing_agent import TestingWorkspace
from ai.llm.base import LLMClient, LLMGenerationError
from github.repositories.contents import FetchedFile
from github.utils.exceptions import GitHubPermissionError
from app.tests.ai.workflow.helpers import (
    AUTH_FORM,
    AUTH_SERVICE,
    AUTH_STORE,
    FILES,
    LOGIN_SCREEN,
    FakeSource,
    ScriptedLLM,
    good_analysis,
    good_selection,
)

TASKS = [
    {
        "id": "T1", "title": "Guard password submission", "description": "Do not call login when the submitted password is empty.",
        "type": "backend", "priority": "high", "dependencies": [],
        "estimated_complexity": "small",
    },
    {
        "id": "T2", "title": "Add tests", "description": "Cover it.",
        "type": "testing", "priority": "medium", "dependencies": ["T1"],
        "estimated_complexity": "small",
    },
]


async def _seed(
    approval="approved",
    plan_status="completed",
    tasks=None,
    *,
    visibility="public",
    repository_github_id=None,
):
    async with AsyncSessionLocal() as db:
        user = User(email=f"wf-{uuid4()}@example.com", username=f"wf_{uuid4().hex[:8]}")
        db.add(user)
        await db.flush()

        account = GitHubAccount(
            user_id=user.id,
            github_id=uuid4().int % 2_000_000_000,
            github_username=f"gh_{uuid4().hex[:8]}",
            access_token=f"test-token-{uuid4()}",
            granted_scopes=["repo"] if visibility == "private" else [],
            connection_status="private_authorized" if visibility == "private" else "identity_only",
        )
        db.add(account)
        await db.flush()

        repository = Repository(
            github_account_id=account.id,
            github_id=repository_github_id or uuid4().int % 2_000_000_000,
            name="shop", full_name="acme/shop", owner="acme",
            visibility=visibility, default_branch="main",
            html_url="https://github.com/acme/shop",
        )
        db.add(repository)
        await db.flush()

        issue = Issue(
            repository_id=repository.id,
            github_id=uuid4().int % 2_000_000_000,
            number=5, title="Uploads fail", body="x", state="open",
            html_url="https://github.com/acme/shop/issues/5", labels=["bug"],
        )
        db.add(issue)
        await db.flush()

        analysis = IssueAnalysis(
            issue_id=issue.id, status="completed", model_used="mock",
            source_branch="main", source_revision="a" * 40,
            problem_summary="Summary", possible_cause="Cause", severity="high",
            affected_areas=["upload"], recommendations=[],
        )
        db.add(analysis)
        await db.flush()

        plan = EngineeringPlan(
            issue_id=issue.id, analysis_id=analysis.id, status=plan_status,
            approval_status=approval, model_used="mock", summary="S",
            source_branch="main", source_revision="a" * 40,
            approach="A", tasks=tasks or TASKS, testing_strategy=["Check it."],
            review_details=REVIEW_DETAILS,
        )
        db.add(plan)
        await db.commit()

        return {
            "repository": repository.id,
            "account": account.id,
            "user": user.id,
            "plan": plan.id,
            "token": create_access_token(str(user.id)),
        }


def _auth(seed):
    return {"Authorization": f"Bearer {seed['token']}"}


UPLOAD_FILES = {"backend/app/upload.py": "def upload():\n    return 1\n", "README.md": "# shop"}
FIRST_PROPOSAL = FILES[AUTH_FORM].replace("=> login(password)", "=> password.trim() ? login(password) : undefined") + "\n// validated proposal\n"


def _patch_github(files=None):
    client = MagicMock()
    client.close = AsyncMock()
    client.get = AsyncMock(return_value={"object": {"sha": "a" * 40}})

    return (
        patch(
            "app.services.workflow_service.GitHubAccountClientService.create_client",
            return_value=client,
        ),
        patch(
            "app.services.workflow_service.GitHubRepositorySource",
            side_effect=lambda _client, source_ref=None: FakeSource(files or UPLOAD_FILES),
        ),
    )


async def _start(client: AsyncClient, seed, files=None, *, plan_id=None, request_id=None):
    client_patch, tree_patch = _patch_github(files)
    payload = {"repository_id": str(seed["repository"]), "issue_number": 5}
    if plan_id is not None:
        payload["plan_id"] = str(plan_id)
    if request_id is not None:
        payload["request_id"] = str(request_id)

    with client_patch, tree_patch:
        return await client.post(
            "/api/v1/workflows",
            json=payload,
            headers=_auth(seed),
        )


class CodingLLM(LLMClient):
    def __init__(self, *, task_id="T1", path=AUTH_FORM, new_content=None, error=None, wait_started=None, wait_release=None):
        self.task_id = task_id
        self.path = path
        self.new_content = new_content
        self.error = error
        self.wait_started = wait_started
        self.wait_release = wait_release
        self.prompts = []

    @property
    def model_name(self):
        return "deterministic-coding"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        self.prompts.append(user_prompt)
        if self.wait_started:
            self.wait_started.set()
        if self.wait_release:
            await self.wait_release.wait()
        if self.error:
            raise self.error
        return response_model.model_validate({
            "task_id": self.task_id, "summary": "Guard password handling.",
            "files": [{"path": self.path, "action": "modify", "explanation": "Avoid the crash.",
                       "new_content": self.new_content if self.new_content is not None else FIRST_PROPOSAL,
                       "patch": None, "original_content": None}],
            "risk_notes": "Review the login flow.", "dependencies_added": [],
            "requirement_evidence": [{"requirement": user_prompt.split("- Title: ", 1)[1].split("\n", 1)[0], "paths": [self.path], "explanation": "Implement the assigned password behavior in the scoped source."}],
        })


class PostChangeLLM(LLMClient):
    @property
    def model_name(self):
        return "deterministic-post-change"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        if response_model is ReviewAgentOutput:
            return response_model.model_validate({
                "summary": "Validated patch reviewed.", "findings": [],
                "maintainability_score": 7,
                "maintainability_rationale": "The proposal is focused and bounded.",
            })
        if response_model is DocumentationAgentOutput:
            return response_model.model_validate({
                "pr_title": "Guard authentication handling",
                "pr_description": "## Summary\nGuard auth.\n\n## Implementation\nFocused change.\n\n## Testing\nNot run.\n\n## Risks\nReview required.",
                "changelog": "Guard authentication handling.",
            })
        raise NotImplementedError(response_model)


class DocumentationFailureLLM(PostChangeLLM):
    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        if response_model is DocumentationAgentOutput:
            raise LLMGenerationError("Documentation generation failed safely.")
        return await super().generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=response_model,
        )


class ReviewBillingFailureLLM(PostChangeLLM):
    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        if response_model is ReviewAgentOutput:
            raise LLMGenerationError(
                "Gemini billing is unavailable for this project. Review the provider billing account before retrying.",
                code="AI_PROVIDER_BILLING_REQUIRED",
                retryable=False,
                http_status=402,
            )
        return await super().generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=response_model,
        )


async def _start_verified(client, seed, *, tasks_files=FILES):
    llm = ScriptedLLM(good_selection(), good_analysis())
    with patch("app.services.workflow_service.get_llm_client", return_value=llm):
        response = await _start(client, seed, files=tasks_files)
    assert response.status_code == 200
    return response.json()


def _execution_patches(coding_llm):
    github_client = MagicMock()
    github_client.close = AsyncMock()

    async def fetch(_self, owner, repo, path, ref, **kwargs):
        text = FILES[path]
        return FetchedFile(path=path, text=text, size=len(text))

    return (
        patch("app.services.workflow_service.GitHubAccountClientService.create_client", return_value=github_client),
        patch("app.services.workflow_service.get_llm_client", return_value=coding_llm),
        patch("app.services.workflow_service.BranchManager.prepare_isolated_branch", new_callable=AsyncMock,
              return_value={"name": "devpilot/issue-5-publication", "status": "proposed_local", "created": False,
                            "verified": False,
                            "base_branch": "main", "base_sha": "a" * 40, "head_sha": None}),
        patch("app.services.workflow_service.RepositoryContentFetcher.get_file", new=fetch),
    )


@pytest.mark.asyncio
async def test_start_requires_authentication(client: AsyncClient):
    response = await client.post(
        "/api/v1/workflows",
        json={"repository_id": str(uuid4()), "issue_number": 1},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_start_runs_workflow_and_returns_timeline(client: AsyncClient):
    seed = await _seed()

    response = await _start(client, seed)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready_for_execution"
    assert body["current_task_id"] is None
    assert [t["id"] for t in body["tasks"]] == ["T1", "T2"]
    assert body["tasks"][0]["status"] == "pending"
    assert body["tasks"][0]["diagnostic"]["code"] == "TASK_SCOPE_UNVERIFIED"
    assert body["tasks"][0]["diagnostic"]["blocked"] is True
    assert body["repository_understanding"]["total_files"] == 2
    assert body["source_revision"] == "a" * 40

    stages = {s["key"]: s["status"] for s in body["stages"]}
    assert stages["plan_approval"] == "completed"
    assert stages["coordinator"] == "completed"
    assert stages["coding"] == "pending"
    assert body["events"][-1]["stage"] == "coordinator"
    assert body["events"][-1]["status"] == "blocked"


@pytest.mark.asyncio
async def test_unique_basename_is_evidenced_but_requires_a_new_approved_plan(client: AsyncClient):
    basename_task = {**TASKS[0], "proposed_files": ["AuthForm.tsx"]}
    seed = await _seed(tasks=[basename_task])
    async with AsyncSessionLocal() as db:
        plan = await db.get(EngineeringPlan, seed["plan"])
        plan.review_details = {
            **plan.review_details,
            "required_files": [{
                "path": "AuthForm.tsx", "action": "modify",
                "provenance": "ai_suggestion", "rationale": "Implement password validation.",
            }],
        }
        await db.commit()

    run = await _start_verified(client, seed)
    task = run["tasks"][0]

    assert task["status"] == "pending"
    assert task["diagnostic"]["code"] == "TASK_SCOPE_REQUIRES_APPROVAL"
    assert task["diagnostic"]["path_resolution"] == {
        "requested_path": "AuthForm.tsx",
        "status": "unique_basename",
        "resolved_path": AUTH_FORM,
        "matches": [AUTH_FORM],
    }
    assert "new plan version" in task["diagnostic"]["next_action"]
    assert task["related_files"] == ["AuthForm.tsx"]
    assert task["related_files_verified"] is False


@pytest.mark.asyncio
async def test_unique_basename_scope_revision_is_append_only_and_requires_renewed_approval(client: AsyncClient):
    basename_task = {**TASKS[0], "proposed_files": ["AuthForm.tsx"]}
    seed = await _seed(tasks=[basename_task])
    async with AsyncSessionLocal() as db:
        plan = await db.get(EngineeringPlan, seed["plan"])
        plan.review_details = {
            **plan.review_details,
            "required_files": [{
                "path": "AuthForm.tsx", "action": "modify",
                "provenance": "ai_suggestion", "rationale": "Implement password validation.",
            }],
        }
        await db.commit()

    old_run = await _start_verified(client, seed)
    response = await client.post(
        f"/api/v1/workflows/{old_run['id']}/scope-revision",
        json={"selections": {}}, headers=_auth(seed),
    )
    assert response.status_code == 200
    revised = response.json()
    assert revised["id"] != str(seed["plan"])
    assert revised["approval_status"] == "awaiting_approval"
    assert revised["tasks"][0]["proposed_files"] == [AUTH_FORM]
    assert revised["review_details"]["required_files"][0]["requested_path"] == "AuthForm.tsx"
    assert revised["review_details"]["required_files"][0]["path"] == AUTH_FORM

    blocked = await _start(client, seed, files=FILES, plan_id=revised["id"])
    assert blocked.status_code == 400
    approve = await client.post(
        f"/api/v1/github/repositories/{seed['repository']}/issues/5/engineering-plan/{revised['id']}/approve",
        headers=_auth(seed),
    )
    assert approve.status_code == 200

    llm = ScriptedLLM(good_selection(), good_analysis())
    client_patch, tree_patch = _patch_github(FILES)
    with client_patch, tree_patch, patch("app.services.workflow_service.get_llm_client", return_value=llm):
        new_run_response = await client.post(
            "/api/v1/workflows",
            json={"repository_id": str(seed["repository"]), "issue_number": 5, "plan_id": revised["id"]},
            headers=_auth(seed),
        )
    assert new_run_response.status_code == 200
    new_run = new_run_response.json()
    assert new_run["id"] != old_run["id"]
    assert new_run["plan_id"] == revised["id"]
    assert new_run["tasks"][0]["related_files"] == [AUTH_FORM]
    assert new_run["tasks"][0]["related_files_verified"] is True

    old_saved = (await client.get(f"/api/v1/workflows/{old_run['id']}", headers=_auth(seed))).json()
    assert old_saved["plan_id"] == str(seed["plan"])
    assert old_saved["tasks"][0]["related_files"] == ["AuthForm.tsx"]


@pytest.mark.asyncio
async def test_ambiguous_scope_revision_requires_a_supported_explicit_selection(client: AsyncClient):
    basename_task = {**TASKS[0], "proposed_files": ["AuthForm.tsx"]}
    seed = await _seed(tasks=[basename_task])
    async with AsyncSessionLocal() as db:
        plan = await db.get(EngineeringPlan, seed["plan"])
        plan.review_details = {
            **plan.review_details,
            "required_files": [{
                "path": "AuthForm.tsx", "action": "modify",
                "provenance": "ai_suggestion", "rationale": "Implement password validation.",
            }],
        }
        await db.commit()
    duplicate = "legacy/AuthForm.tsx"
    run = await _start_verified(client, seed, tasks_files={**FILES, duplicate: "export const legacy = true\n"})
    assert run["tasks"][0]["diagnostic"]["code"] == "TASK_SCOPE_AMBIGUOUS"

    missing = await client.post(
        f"/api/v1/workflows/{run['id']}/scope-revision", json={"selections": {}}, headers=_auth(seed),
    )
    assert missing.status_code == 400
    invalid = await client.post(
        f"/api/v1/workflows/{run['id']}/scope-revision",
        json={"selections": {"AuthForm.tsx": "invented/AuthForm.tsx"}}, headers=_auth(seed),
    )
    assert invalid.status_code == 400
    selected = await client.post(
        f"/api/v1/workflows/{run['id']}/scope-revision",
        json={"selections": {"AuthForm.tsx": AUTH_FORM}}, headers=_auth(seed),
    )
    assert selected.status_code == 200
    assert selected.json()["tasks"][0]["proposed_files"] == [AUTH_FORM]


def test_scope_resolution_evidence_is_bound_into_the_task_snapshot_digest():
    base = [{**TASKS[0], "scope_resolutions": []}]
    resolved = [{
        **TASKS[0],
        "scope_resolutions": [{
            "requested_path": "AuthForm.tsx", "status": "unique_basename",
            "resolved_path": AUTH_FORM, "matches": [AUTH_FORM],
        }],
    }]
    assert task_snapshot_digest(base) != task_snapshot_digest(resolved)


@pytest.mark.asyncio
async def test_unapproved_plan_returns_400(client: AsyncClient):
    seed = await _seed(approval="awaiting_approval")

    response = await _start(client, seed)

    assert response.status_code == 400
    assert "approved" in response.text


@pytest.mark.asyncio
async def test_start_is_idempotent_for_the_same_plan(client: AsyncClient):
    seed = await _seed()

    first = (await _start(client, seed)).json()
    second = (await _start(client, seed)).json()

    assert first["id"] == second["id"]


@pytest.mark.asyncio
async def test_get_list_and_cancel(client: AsyncClient):
    seed = await _seed()
    run = (await _start(client, seed)).json()

    fetched = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert fetched.status_code == 200

    listed = await client.get(
        "/api/v1/workflows",
        params={"repository_id": str(seed["repository"]), "issue_number": 5},
        headers=_auth(seed),
    )
    assert [r["id"] for r in listed.json()["runs"]] == [run["id"]]

    cancelled = await client.post(f"/api/v1/workflows/{run['id']}/cancel", headers=_auth(seed))
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    again = await client.post(f"/api/v1/workflows/{run['id']}/cancel", headers=_auth(seed))
    assert again.status_code == 400


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("representation", "persisted_branch", "expected_branch"),
    [
        ("missing", None, None),
        ("null", None, None),
        (
            "legacy",
            "devpilot/issue-4-T1",
            {
                "name": "devpilot/issue-4-T1",
                "status": "legacy_unverified",
                "created": False,
                "verified": False,
            },
        ),
        (
            "structured",
            {
                "name": "devpilot/issue-5-run-demo",
                "status": "created_remote",
                "created": True,
                "base_branch": "main",
                "base_sha": "a" * 40,
                "head_sha": "a" * 40,
            },
            {
                "name": "devpilot/issue-5-run-demo",
                "status": "created_remote",
                "created": True,
                "base_branch": "main",
                "base_sha": "a" * 40,
                "head_sha": "a" * 40,
            },
        ),
    ],
)
async def test_workflow_reads_normalize_persisted_branch_formats(
    client: AsyncClient, representation, persisted_branch, expected_branch
):
    seed = await _seed()
    run = (await _start(client, seed)).json()

    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(task) for task in stored.tasks]
        if representation == "missing":
            tasks[0].pop("branch", None)
        else:
            tasks[0]["branch"] = persisted_branch
        stored.tasks = tasks
        await db.commit()

    detail = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    listed = await client.get("/api/v1/workflows", headers=_auth(seed))

    assert detail.status_code == 200
    assert listed.status_code == 200
    assert detail.json()["tasks"][0]["branch"] == expected_branch
    listed_run = next(item for item in listed.json()["runs"] if item["id"] == run["id"])
    assert listed_run["tasks"][0]["branch"] == expected_branch


@pytest.mark.asyncio
async def test_other_users_cannot_read_a_run(client: AsyncClient):
    owner = await _seed()
    stranger = await _seed()
    run = (await _start(client, owner)).json()

    response = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(stranger))

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_without_an_ai_provider_the_run_uses_the_heuristic_and_says_so(client: AsyncClient):
    seed = await _seed()

    body = (await _start(client, seed)).json()

    understanding = body["repository_understanding"]
    assert understanding["analysis_mode"] == "heuristic"
    assert "GEMINI_API_KEY" in understanding["fallback_reason"]
    assert all(task["related_files_verified"] is False for task in body["tasks"])


@pytest.mark.asyncio
async def test_with_an_ai_provider_files_are_verified_and_attached_to_tasks(client: AsyncClient):
    seed = await _seed()
    llm = ScriptedLLM(good_selection(), good_analysis())

    with patch("app.services.workflow_service.get_llm_client", return_value=llm):
        response = await _start(client, seed, files=FILES)

    assert response.status_code == 200
    body = response.json()
    understanding = body["repository_understanding"]

    assert understanding["analysis_mode"] == "ai"
    assert understanding["model_used"] == "scripted-model"
    assert understanding["fallback_reason"] is None
    assert {f["path"] for f in understanding["relevant_files"]} == {
        AUTH_FORM, AUTH_SERVICE, LOGIN_SCREEN, AUTH_STORE,
    }

    first = body["tasks"][0]
    assert first["id"] == "T1"
    assert first["related_files"] == [AUTH_FORM, AUTH_SERVICE]
    assert first["related_files_verified"] is True


@pytest.mark.asyncio
async def test_missing_workflow_returns_404(client: AsyncClient):
    seed = await _seed()
    missing = uuid4()

    fetched = await client.get(f"/api/v1/workflows/{missing}", headers=_auth(seed))
    cancelled = await client.post(f"/api/v1/workflows/{missing}/cancel", headers=_auth(seed))

    assert fetched.status_code == 404
    assert cancelled.status_code == 404


@pytest.mark.asyncio
async def test_execute_coding_task_persists_trusted_diff_and_proposed_branch(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    llm = CodingLLM()
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 200
    task = response.json()["tasks"][0]
    assert task["status"] == "completed"
    assert task["branch"]["status"] == "proposed_local"
    assert task["code_change"]["files"][0]["original_content"] == FILES[AUTH_FORM]
    assert "--- a/src/components/AuthForm.tsx" in task["code_change"]["files"][0]["patch"]
    assert FILES[AUTH_FORM] in llm.prompts[0]
    task_events = [event for event in response.json()["events"] if event["task_id"] == "T1"]
    assert {event["status"] for event in task_events} >= {"running", "completed"}
    assert all("data" not in event for event in response.json()["events"])
    restored = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert restored.json()["events"] == response.json()["events"]


@pytest.mark.asyncio
async def test_read_only_repository_access_generates_local_proposal_without_remote_writes(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)

    class ReadOnlyGitHub:
        last_rate_limit = None

        def __init__(self):
            self.reads = []
            self.mutations = []

        async def close(self):
            return None

        async def get(self, endpoint, *, params=None):
            self.reads.append((endpoint, params))
            if endpoint == "/repos/acme/shop":
                return {"default_branch": "main", "permissions": {"pull": True, "push": False}}
            if endpoint.endswith("/git/ref/heads/main"):
                return {"object": {"sha": "a" * 40}}
            if "/branches/" in endpoint:
                raise AssertionError("Coding must not inspect future remote publication branch collisions.")
            if "/contents/" in endpoint:
                path = endpoint.split("/contents/", 1)[1]
                text = FILES[path]
                return {
                    "type": "file",
                    "size": len(text.encode()),
                    "encoding": "base64",
                    "content": base64.b64encode(text.encode()).decode(),
                }
            raise AssertionError((endpoint, params))

        async def post(self, endpoint, *, json=None, params=None):
            self.mutations.append(("POST", endpoint))
            raise AssertionError("Coding must not write to GitHub.")

        async def patch(self, endpoint, *, json=None, params=None):
            self.mutations.append(("PATCH", endpoint))
            raise AssertionError("Coding must not write to GitHub.")

    github = ReadOnlyGitHub()
    with (
        patch("app.services.workflow_service.GitHubAccountClientService.create_client", return_value=github),
        patch("app.services.workflow_service.get_llm_client", return_value=CodingLLM()),
    ):
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )

    assert response.status_code == 200, response.text
    task = response.json()["tasks"][0]
    assert task["status"] == "completed"
    assert task["branch"] == {
        "name": "devpilot/issue-5-publication",
        "status": "proposed_local",
        "created": False,
        "verified": False,
        "base_branch": "main",
        "base_sha": "a" * 40,
        "head_sha": None,
    }
    assert github.mutations == []
    assert not any("/branches/" in endpoint for endpoint, _ in github.reads)


@pytest.mark.asyncio
async def test_revoked_source_read_access_blocks_coding_before_generation(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)

    github = MagicMock()
    github.close = AsyncMock()
    github.get = AsyncMock(side_effect=GitHubPermissionError("Repository read access was revoked."))
    github.post = AsyncMock()
    llm = CodingLLM()
    with (
        patch("app.services.workflow_service.GitHubAccountClientService.create_client", return_value=github),
        patch("app.services.workflow_service.get_llm_client", return_value=llm),
    ):
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )

    assert response.status_code == 200
    task = response.json()["tasks"][0]
    assert task["status"] == "failed"
    assert task["diagnostic"]["code"] == "GITHUB_PERMISSION_REQUIRED"
    assert not llm.prompts
    github.post.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["create", "delete"])
async def test_file_actions_and_server_patches_survive_api_readback(client: AsyncClient, action):
    path = "src/passwordHelper.ts" if action == "create" else AUTH_FORM
    task = {**TASKS[0], "title": "Create password helper" if action == "create" else "Remove obsolete password form"}
    seed = await _seed(tasks=[task])
    if action == "create":
        async with AsyncSessionLocal() as db:
            plan = await db.get(EngineeringPlan, seed["plan"])
            plan.review_details = {**plan.review_details, "required_files": [{"path": path, "action": "create", "provenance": "ai_suggestion", "rationale": "Explicit approved fixture scope"}]}
            plan.tasks = [{**task, "proposed_files": [path]}]
            await db.commit()
    run = await _start_verified(client, seed)
    class ActionLLM(CodingLLM):
        async def generate_structured(self, *, response_model, user_prompt, **kwargs):
            self.prompts.append(user_prompt)
            return response_model.model_validate({
                "task_id": "T1", "summary": "Propose the approved file action.",
                "files": [{"path": path, "action": action, "explanation": "Perform the requested file action.", "new_content": "export const hasPassword = (value: string) => value.trim().length > 0;\n" if action == "create" else None}],
                "requirement_evidence": [{"requirement": task["title"], "paths": [path], "explanation": "The proposed file action implements this approved requirement."}],
            })
    patches = _execution_patches(ActionLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 200
    assert response.json()["tasks"][0]["status"] == "completed", response.json()["errors"]
    file = response.json()["tasks"][0]["code_change"]["files"][0]
    assert file["action"] == action
    assert file["original_content"] == (None if action == "create" else FILES[AUTH_FORM])
    if action == "delete":
        assert "+++ /dev/null" in file["patch"] and file["new_content"] is None
    else:
        assert "@@ -0,0" in file["patch"]
    restored = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert restored.json()["tasks"][0]["code_change"]["files"][0] == file


@pytest.mark.asyncio
async def test_later_task_uses_prior_validated_change_as_its_baseline(client: AsyncClient):
    seed = await _seed(tasks=[
        {**TASKS[0]},
        {**TASKS[0], "id": "T2", "title": "Continue auth fix", "dependencies": ["T1"]},
    ])
    run = await _start_verified(client, seed)

    first_llm = CodingLLM()
    patches = _execution_patches(first_llm)
    with patches[0], patches[1], patches[2], patches[3]:
        first = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert first.status_code == 200
    assert first.json()["status"] == "ready_for_execution"
    assert {stage["key"]: stage["status"] for stage in first.json()["stages"]}["coding"] == "running"
    fetched = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert fetched.json()["tasks"][1]["status"] == "ready"
    assert {stage["key"]: stage["status"] for stage in fetched.json()["stages"]}["coding"] == "running"
    # Legacy partial runs may have been persisted as pending; GET normalizes
    # the aggregate without requiring a new provider call or rewriting history.
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        stored.stage_status = {**stored.stage_status, "coding": "pending"}
        await db.commit()
    restored = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert {stage["key"]: stage["status"] for stage in restored.json()["stages"]}["coding"] == "running"

    second_llm = CodingLLM(
        task_id="T2",
        new_content=FIRST_PROPOSAL + "\nexport const passwordRequired = true;\n",
    )
    patches = _execution_patches(second_llm)
    with patches[0], patches[1], patches[2], patches[3]:
        second = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed))
    assert second.status_code == 200
    assert "// validated proposal" in second_llm.prompts[0]
    assert second.json()["status"] == "coding_complete"
    assert second.json()["completed_at"] is None
    assert second.json()["coding_status"] == "completed"
    assert {stage["key"]: stage["status"] for stage in second.json()["stages"]}["coding"] == "completed"


@pytest.mark.asyncio
async def test_unrelated_completed_proposal_is_not_used_as_an_execution_baseline(client: AsyncClient):
    seed = await _seed(tasks=[
        {**TASKS[0]},
        {**TASKS[0], "id": "T2", "title": "Add independent login telemetry", "dependencies": []},
    ])
    run = await _start_verified(client, seed)

    first_patches = _execution_patches(CodingLLM())
    with first_patches[0], first_patches[1], first_patches[2], first_patches[3]:
        first = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert first.status_code == 200
    assert first.json()["tasks"][1]["status"] == "ready"

    independent_proposal = FILES[AUTH_FORM] + "\nexport const loginTelemetryEnabled = true;\n"
    second_llm = CodingLLM(task_id="T2", new_content=independent_proposal)
    second_patches = _execution_patches(second_llm)
    with second_patches[0], second_patches[1], second_patches[2], second_patches[3]:
        second = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed))

    assert second.status_code == 200, second.text
    changed = second.json()["tasks"][1]["code_change"]["files"][0]
    assert changed["original_content"] == FILES[AUTH_FORM]
    assert "// validated proposal" not in second_llm.prompts[0]
    restored = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert restored.json()["tasks"][1]["code_change"]["files"][0] == changed


@pytest.mark.asyncio
async def test_dependent_task_can_modify_file_created_by_completed_task(client: AsyncClient):
    path = "src/generated/MinuteFormatter.kt"
    first_title = "Create minute formatter"
    second_title = "Add negative-minute handling to formatter"
    tasks = [
        {**TASKS[0], "title": first_title, "description": "Create the approved Kotlin formatter.", "proposed_files": [path]},
        {**TASKS[0], "id": "T2", "title": second_title, "description": "Reject negative minute values in the formatter.", "dependencies": ["T1"], "proposed_files": [path]},
    ]
    seed = await _seed(tasks=tasks)
    async with AsyncSessionLocal() as db:
        plan = await db.get(EngineeringPlan, seed["plan"])
        plan.review_details = {
            **plan.review_details,
            "required_files": [{
                "path": path,
                "action": "create",
                "provenance": "ai_suggestion",
                "rationale": "Approved shared implementation file.",
            }],
        }
        await db.commit()
    run = await _start_verified(client, seed)
    created = "fun formatMinutes(value: Long) = \"$value minutes\"\n"
    updated = "fun formatMinutes(value: Long): String {\n    require(value >= 0)\n    return \"$value minutes\"\n}\n"

    class FileLLM(CodingLLM):
        def __init__(self, task_id, title, action, content):
            super().__init__(task_id=task_id, path=path, new_content=content)
            self.title = title
            self.action = action

        async def generate_structured(self, *, response_model, user_prompt, **kwargs):
            self.prompts.append(user_prompt)
            return response_model.model_validate({
                "task_id": self.task_id,
                "summary": "Implement the approved formatter behavior.",
                "files": [{
                    "path": path,
                    "action": self.action,
                    "explanation": "Implement the assigned Kotlin behavior.",
                    "new_content": self.new_content,
                }],
                "requirement_evidence": [{
                    "requirement": self.title,
                    "paths": [path],
                    "explanation": "The scoped formatter implements the approved task.",
                }],
            })

    first_patches = _execution_patches(FileLLM("T1", first_title, "create", created))
    with first_patches[0], first_patches[1], first_patches[2], first_patches[3]:
        first = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert first.status_code == 200
    assert first.json()["tasks"][1]["status"] == "ready"

    second_llm = FileLLM("T2", second_title, "modify", updated)
    second_patches = _execution_patches(second_llm)
    with second_patches[0], second_patches[1], second_patches[2], second_patches[3]:
        second = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed))
    assert second.status_code == 200, second.text
    second_task = second.json()["tasks"][1]
    assert second_task["status"] == "completed"
    changed = second_task["code_change"]["files"][0]
    assert changed["action"] == "modify"
    assert changed["original_content"] == created
    assert "-fun formatMinutes(value: Long)" in changed["patch"]
    assert "+    require(value >= 0)" in changed["patch"]
    assert created in second_llm.prompts[0]


@pytest.mark.asyncio
async def test_execution_rejects_tampered_saved_task_snapshot_before_provider_call(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(item) for item in stored.tasks]
        tasks[0]["dependencies"] = ["T2"]
        stored.tasks = tasks
        flag_modified(stored, "tasks")
        await db.commit()

    with patch("app.services.workflow_service.get_llm_client") as provider:
        rejected = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute",
            headers=_auth(seed),
        )
    assert rejected.status_code == 409
    assert rejected.json()["error"]["code"] == "WORKFLOW_TASK_SNAPSHOT_INVALID"
    provider.assert_not_called()
    restored = (await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))).json()
    assert restored["tasks"][0]["status"] == "pending"
    assert restored["tasks"][0]["diagnostic"]["code"] == "WORKFLOW_TASK_SNAPSHOT_INVALID"
    assert restored["tasks"][0]["code_change"] is None


@pytest.mark.asyncio
async def test_execute_rejects_unknown_dependency_duplicate_wrong_agent_and_owner(client: AsyncClient):
    seed = await _seed(tasks=[
        {**TASKS[0]},
        {**TASKS[0], "id": "T2", "title": "Second backend", "dependencies": ["T1"]},
    ])
    run = await _start_verified(client, seed)
    unknown = await client.post(
        f"/api/v1/workflows/{run['id']}/tasks/UNKNOWN/execute", headers=_auth(seed))
    blocked = await client.post(
        f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed))
    assert unknown.status_code == 400
    assert blocked.status_code == 409 and "prerequisite" in blocked.text

    llm = CodingLLM(); patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2], patches[3]:
        first = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert first.status_code == 200
    duplicate = await client.post(
        f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert duplicate.status_code == 409
    saved = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert saved.json()["tasks"][0]["status"] == "completed"
    assert saved.json()["tasks"][0]["diagnostic"] is None

    wrong_agent_seed = await _seed()
    wrong_run = await _start_verified(client, wrong_agent_seed)
    # T2 is a testing-agent task and T1 is still incomplete, so dependency enforcement wins first.
    wrong = await client.post(
        f"/api/v1/workflows/{wrong_run['id']}/tasks/T2/execute", headers=_auth(wrong_agent_seed))
    assert wrong.status_code in (400, 409)

    stranger = await _seed()
    forbidden = await client.post(
        f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(stranger))
    assert forbidden.status_code == 403


@pytest.mark.asyncio
async def test_provider_failure_is_persisted_and_retryable(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    llm = CodingLLM(error=LLMGenerationError("provider secret detail"))
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 200
    body = response.json()
    assert body["tasks"][0]["status"] == "failed"
    assert body["tasks"][0]["code_change"] is None
    assert "provider secret detail" not in " ".join(body["errors"])
    assert body["tasks"][0]["diagnostic"]["code"] == "AI_GENERATION_FAILED"
    assert body["tasks"][0]["diagnostic"]["phase"] == "generation"
    cancelled = await client.post(f"/api/v1/workflows/{run['id']}/cancel", headers=_auth(seed))
    assert cancelled.json()["status"] == "cancelled"
    restored = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert restored.json()["status"] == "cancelled"
    assert restored.json()["tasks"][0]["diagnostic"] == body["tasks"][0]["diagnostic"]


@pytest.mark.asyncio
async def test_failed_task_retry_uses_latest_outcome_and_keeps_failure_event(client: AsyncClient):
    # Both tasks intentionally share a repository-verified source file. This
    # keeps the regression focused on retry reconciliation rather than the
    # separate unverified-scope gate used by the generic testing fixture.
    seed = await _seed(tasks=[
        {**TASKS[0]},
        {
            **TASKS[0],
            "id": "T2",
            "title": "Complete password submission guard",
            "dependencies": ["T1"],
        },
    ])
    run = await _start_verified(client, seed)

    first_patches = _execution_patches(CodingLLM(task_id="T1"))
    with first_patches[0], first_patches[1], first_patches[2], first_patches[3]:
        first = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert first.status_code == 200
    assert first.json()["current_task_id"] == "T2"
    assert first.json()["tasks"][1]["status"] == "ready"

    failed_patches = _execution_patches(CodingLLM(
        task_id="T2", error=LLMGenerationError("deterministic retry fixture failure")
    ))
    with failed_patches[0], failed_patches[1], failed_patches[2], failed_patches[3]:
        failed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed)
        )
    assert failed.status_code == 200
    assert failed.json()["tasks"][1]["status"] == "failed"
    assert next(stage for stage in failed.json()["stages"] if stage["key"] == "coding")["status"] == "failed"

    retry_patches = _execution_patches(CodingLLM(
        task_id="T2",
        new_content=FIRST_PROPOSAL + "\nexport const retryRegression = () => true;\n",
    ))
    with retry_patches[0], retry_patches[1], retry_patches[2], retry_patches[3]:
        retried = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed)
        )
    assert retried.status_code == 200
    body = retried.json()
    assert body["status"] == "coding_complete"
    assert body["current_task_id"] is None
    assert [task["status"] for task in body["tasks"]] == ["completed", "completed"]
    assert next(stage for stage in body["stages"] if stage["key"] == "coding")["status"] == "completed"
    t2_events = [event for event in body["events"] if event.get("task_id") == "T2"]
    assert any(event["status"] == "failed" for event in t2_events)
    assert t2_events[-1]["status"] == "completed"


@pytest.mark.asyncio
@pytest.mark.parametrize("code, status", [("AI_TIMEOUT", None), ("AI_OUTPUT_INVALID", None), ("AI_PROVIDER_BUSY", 503)])
async def test_coded_provider_failures_survive_readback_without_sensitive_details(client: AsyncClient, code, status):
    seed = await _seed()
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM(error=LLMGenerationError("secret-provider-body", code=code, http_status=status)))
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 200
    saved = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    diagnostic = saved.json()["tasks"][0]["diagnostic"]
    assert diagnostic["code"] == code and diagnostic["phase"] == "generation"
    assert diagnostic.get("provider_http_status") == status
    assert "secret-provider-body" not in saved.text


@pytest.mark.asyncio
async def test_client_cleanup_cannot_replace_a_saved_failure_diagnostic(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM(error=LLMGenerationError("private-provider-detail", code="AI_TIMEOUT")))
    with patches[0] as factory, patches[1], patches[2], patches[3]:
        factory.return_value.close.side_effect = RuntimeError("private-cleanup-detail")
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 200
    saved = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert saved.json()["tasks"][0]["diagnostic"]["code"] == "AI_TIMEOUT"
    assert "private-" not in saved.text


@pytest.mark.asyncio
async def test_concurrent_execution_accepts_exactly_one_result(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    started, release = asyncio.Event(), asyncio.Event()
    llm = CodingLLM(wait_started=started, wait_release=release)
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2], patches[3]:
        first = asyncio.create_task(client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)))
        await asyncio.wait_for(started.wait(), timeout=5)
        second = asyncio.create_task(client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)))
        await asyncio.sleep(0.05)
        release.set()
        responses = await asyncio.wait_for(asyncio.gather(first, second), timeout=10)
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert len(llm.prompts) == 1


@pytest.mark.asyncio
async def test_comment_only_functional_proposal_fails_without_unlocking_dependencies(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM(new_content=FILES[AUTH_FORM] + "\n// Implement password guard\n"))
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    body = response.json()
    assert response.status_code == 200
    assert body["tasks"][0]["status"] == "failed"
    assert body["tasks"][0]["code_change"] is None
    assert body["tasks"][0]["diagnostic"]["code"] == "PROPOSAL_NON_IMPLEMENTATION"
    assert body["tasks"][1]["status"] == "pending"
    restored = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert restored.json()["tasks"][0]["diagnostic"] == body["tasks"][0]["diagnostic"]


@pytest.mark.asyncio
async def test_documentation_task_may_propose_documentation_only_change(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0], "type": "documentation", "title": "Document password handling"}])
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM(new_content="// Password submission entry point\n" + FILES[AUTH_FORM]))
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.json()["tasks"][0]["status"] == "completed", response.json()["errors"]


@pytest.mark.asyncio
@pytest.mark.parametrize("task_type", ["other", "documentation"])
async def test_inspection_task_is_blocked_without_provider_or_branch_requests(client: AsyncClient, task_type):
    seed = await _seed(tasks=[{**TASKS[0], "type": task_type, "title": "Define UI requirements and design specifications"}])
    run = await _start_verified(client, seed)
    llm = CodingLLM()
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2] as branch, patches[3]:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    body = response.json()
    assert response.status_code == 409
    saved = (await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))).json()
    assert saved["tasks"][0]["status"] == "pending"
    assert saved["tasks"][0]["diagnostic"]["code"] == "TASK_CLARIFICATION_REQUIRED"
    assert saved["tasks"][0]["code_change"] is None
    assert not llm.prompts
    branch.assert_not_awaited()


@pytest.mark.asyncio
async def test_model_clarification_is_persisted_without_a_proposal(client: AsyncClient):
    class ClarifyingLLM(CodingLLM):
        async def generate_structured(self, *, response_model, **kwargs):
            return response_model.model_validate({"task_id": "T1", "summary": "Specifications missing", "outcome": "clarification_required", "clarification_reason": "missing_requirements", "files": []})
    seed = await _seed()
    run = await _start_verified(client, seed)
    patches = _execution_patches(ClarifyingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    task = response.json()["tasks"][0]
    assert task["status"] == "pending" and task["code_change"] is None
    assert task["diagnostic"]["code"] == "TASK_CLARIFICATION_REQUIRED"
    assert task["diagnostic"]["blocked"] and not task["diagnostic"]["retryable"]


@pytest.mark.asyncio
async def test_preflight_rejection_is_retained_and_cancelled_run_never_executes(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        stored.context = {**stored.context, "source_revision": None}
        await db.commit()
    response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 400
    saved = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert saved.json()["tasks"][0]["diagnostic"]["code"] == "SOURCE_REVISION_MISSING"
    assert saved.json()["tasks"][0]["status"] == "pending"
    cancelled = await client.post(f"/api/v1/workflows/{run['id']}/cancel", headers=_auth(seed))
    assert cancelled.json()["status"] == "cancelled"
    with patch("app.services.workflow_service.get_llm_client") as provider:
        rejected = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert rejected.status_code == 400
    provider.assert_not_called()
    restored = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert restored.json()["status"] == "cancelled"
    assert restored.json()["tasks"][0]["diagnostic"] == saved.json()["tasks"][0]["diagnostic"]


@pytest.mark.asyncio
async def test_post_change_agents_require_completed_owned_run_and_persist_results(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)

    early = await client.post(
        f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
    )
    assert early.status_code == 400

    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert completed.status_code == 200
    assert completed.json()["tasks"][0]["status"] == "completed", completed.json()["errors"]

    stranger = await _seed()
    forbidden = await client.post(
        f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(stranger)
    )
    assert forbidden.status_code == 403

    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert response.status_code == 200
    result = response.json()["post_change"]
    assert result["status"] == "completed"
    assert result["testing"]["status"] == "not_run"
    assert result["testing"]["coverage_percent"] is None
    assert result["review"]["model_used"] == "deterministic-post-change"
    assert result["documentation"]["publication_status"] == "preview_only"
    stage_status = {stage["key"]: stage["status"] for stage in response.json()["stages"]}
    assert stage_status["impact_analysis"] == "completed"
    assert stage_status["testing"] == "skipped"
    assert stage_status["review"] == "completed"
    assert stage_status["documentation"] == "completed"
    downstream_events = [event for event in response.json()["events"] if event["stage"] in {"impact_analysis", "testing", "review", "documentation"}]
    assert [(event["stage"], event["status"]) for event in downstream_events[-4:]] == [
        ("impact_analysis", "completed"),
        ("testing", "skipped"),
        ("review", "completed"),
        ("documentation", "completed"),
    ]

    fetched = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert fetched.status_code == 200
    assert fetched.json()["post_change"] == result

    # Successful results are idempotent and do not need the provider again.
    again = await client.post(
        f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
    )
    assert again.status_code == 200
    assert again.json()["post_change"] == result

    # Explicit execution remains truthful when the approved runner is disabled.
    with (
        patch("app.services.workflow_service.settings.TEST_RUNNER_ENABLED", False),
        patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()),
    ):
        unavailable = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change",
            json={"execute_tests": True},
            headers=_auth(seed),
        )
    assert unavailable.status_code == 200
    unavailable_testing = unavailable.json()["post_change"]["testing"]
    assert unavailable_testing["status"] == "not_run"
    assert unavailable_testing["commands"] == []
    assert "TEST_RUNNER_ENABLED=false" in unavailable_testing["summary"]


@pytest.mark.asyncio
async def test_post_change_explicit_isolated_execution_persists_evidence(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert completed.status_code == 200

    measured = AgentTestingResult(
        status="not_run",
        summary="Python syntax validation passed; no staged regression test was available.",
        recommended_tests=["Run repository regression tests."],
        commands=[CommandResult(
            command="python -m compileall -q .", status="passed", exit_code=0,
            duration_ms=14, output="",
        )],
        coverage_percent=None,
        coverage_tool=None,
        regression_status="not_run",
        execution_environment="Disposable Docker container.",
        execution_availability="available",
        proposal_verification="verified",
        source_revision="a" * 40,
        workspace_digest="b" * 64,
        verified_files=["src/auth.py"],
    )
    with (
        patch("app.services.workflow_service.settings.TEST_RUNNER_ENABLED", True),
        patch("app.services.workflow_service.settings.TEST_RUNNER_IMAGE_DIGEST", "sha256:" + "a" * 64),
        patch(
            "app.services.workflow_service.WorkflowService._prepare_testing_workspace",
            new=AsyncMock(return_value=TestingWorkspace(
                files={"src/auth.py": "export const guarded = true;\n"},
                changed_files=["src/auth.py"],
                source_revision="a" * 40,
                digest="b" * 64,
            )),
        ),
        patch("app.services.workflow_service.TestingAgent.execute", return_value=measured) as execute,
        patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()),
    ):
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change",
            json={"execute_tests": True},
            headers=_auth(seed),
        )

    assert response.status_code == 200
    testing = response.json()["post_change"]["testing"]
    assert testing["commands"][0]["command"] == "python -m compileall -q ."
    assert testing["commands"][0]["status"] == "passed"
    assert testing["commands"][0]["duration_ms"] == 14
    assert testing["regression_status"] == "not_run"
    assert testing["proposal_verification"] == "verified"
    assert testing["source_revision"] == "a" * 40
    assert testing["workspace_digest"] == "b" * 64
    assert response.json()["tasks"][0]["verification"]["test_workspace_digest"] == "b" * 64
    execute.assert_called_once()

    fetched = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert fetched.status_code == 200
    assert fetched.json()["post_change"]["testing"] == testing


@pytest.mark.asyncio
async def test_post_change_provider_failure_persists_and_can_retry(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert completed.status_code == 200

    with patch(
        "app.services.workflow_service.get_llm_client",
        side_effect=RuntimeError("provider credential detail"),
    ):
        failed = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert failed.status_code == 200
    failed_body = failed.json()
    assert failed_body["post_change"]["status"] == "failed"
    assert failed_body["post_change"]["review"] is None
    assert failed_body["post_change"]["testing"]["status"] == "not_run"
    assert failed_body["post_change"]["error_code"] == "AI_PROVIDER_CONFIGURATION"
    assert failed_body["post_change"]["error_retryable"] is False
    assert failed_body["post_change"]["failed_stage"] == "review"
    assert "provider credential detail" not in failed.text

    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        retried = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert retried.status_code == 200
    retried_body = retried.json()
    assert retried_body["post_change"]["status"] == "completed"
    assert all(not item.startswith("post_change:") for item in retried_body["errors"])
    # Retry resumes after the persisted provider failure. It must not duplicate
    # deterministic Impact or Testing history that already completed safely.
    assert len([event for event in retried_body["events"] if event["stage"] == "impact_analysis"]) == 1
    assert len([event for event in retried_body["events"] if event["stage"] == "testing"]) == 1
    assert len([event for event in retried_body["events"] if event["stage"] == "review"]) == 2


@pytest.mark.asyncio
async def test_review_billing_failure_blocks_documentation_and_recovers_without_repeating_upstream(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert completed.status_code == 200

    with patch(
        "app.services.workflow_service.get_llm_client",
        return_value=ReviewBillingFailureLLM(),
    ):
        failed = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert failed.status_code == 200
    body = failed.json()
    result = body["post_change"]
    assert result["status"] == "failed"
    assert result["failed_stage"] == "review"
    assert result["error_code"] == "AI_PROVIDER_BILLING_REQUIRED"
    assert result["error_http_status"] == 402
    assert result["error_retryable"] is False
    assert result["documentation"] is None
    assert next(stage for stage in body["stages"] if stage["key"] == "review")["status"] == "failed"
    assert next(stage for stage in body["stages"] if stage["key"] == "documentation")["status"] == "pending"

    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        retried = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    recovered = retried.json()
    assert retried.status_code == 200
    assert recovered["post_change"]["status"] == "completed"
    assert len([event for event in recovered["events"] if event["stage"] == "impact_analysis"]) == 1
    assert len([event for event in recovered["events"] if event["stage"] == "testing"]) == 1
    assert len([event for event in recovered["events"] if event["stage"] == "review"]) == 2
    assert len([event for event in recovered["events"] if event["stage"] == "documentation"]) == 1


@pytest.mark.asyncio
async def test_documentation_failure_preserves_review_and_is_attributed_to_documentation(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert completed.status_code == 200

    with patch("app.services.workflow_service.get_llm_client", return_value=DocumentationFailureLLM()):
        failed = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert failed.status_code == 200
    body = failed.json()
    assert body["post_change"]["status"] == "failed"
    assert body["post_change"]["review"]["model_used"] == "deterministic-post-change"
    assert body["post_change"]["documentation"] is None
    stage_status = {stage["key"]: stage["status"] for stage in body["stages"]}
    assert stage_status["review"] == "completed"
    assert stage_status["documentation"] == "failed"
    assert body["current_stage"] == "documentation"
    assert body["events"][-1]["agent"] == "Documentation Agent"
    assert body["events"][-1]["stage"] == "documentation"
    assert body["events"][-1]["status"] == "failed"

    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        retried = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert retried.status_code == 200
    retried_body = retried.json()
    assert retried_body["post_change"]["status"] == "completed"
    assert len([event for event in retried_body["events"] if event["stage"] == "review"]) == 1
    assert len([event for event in retried_body["events"] if event["stage"] == "documentation"]) == 2


@pytest.mark.asyncio
async def test_legacy_testing_task_can_finish_as_repository_implementation_work(client: AsyncClient):
    seed = await _seed()
    run = await _start_verified(client, seed)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(item) for item in stored.tasks]
        tasks[1]["agent"] = "testing_agent"
        tasks[1]["related_files"] = [AUTH_FORM]
        tasks[1]["related_files_verified"] = True
        stored.tasks = tasks
        stored.context = {
            **stored.context,
            "task_snapshot_sha256": task_snapshot_digest(tasks),
        }
        flag_modified(stored, "tasks")
        flag_modified(stored, "context")
        await db.commit()

    first_patches = _execution_patches(CodingLLM())
    with first_patches[0], first_patches[1], first_patches[2], first_patches[3]:
        first = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert first.status_code == 200

    second_patches = _execution_patches(CodingLLM(
        task_id="T2",
        new_content=FIRST_PROPOSAL + "\nexport const emptyPasswordRegression = () => !''.trim();\n",
    ))
    with second_patches[0], second_patches[1], second_patches[2], second_patches[3]:
        second = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed)
        )
    assert second.status_code == 200
    body = second.json()
    assert body["status"] == "coding_complete"
    assert body["tasks"][1]["agent"] == "coding_agent"


@pytest.mark.asyncio
async def test_inspection_findings_persist_review_and_unlock_only_after_human_action(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0], "title": "Review existing codebase and layout structure"}, TASKS[1]])
    run = await _start_verified(client, seed)
    # Exact task scope, evidence and SHA are saved during start, with no code edits.
    llm = CodingLLM()
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2] as branch, patches[3]:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 200, response.text
    body = response.json()
    artifact = body["tasks"][0]["findings_artifact"]
    assert artifact["status"] == "review_required"
    assert artifact["plan_id"] == run["plan_id"]
    assert len(artifact["source_revision"]) == 40
    assert body["tasks"][0]["code_change"] is None
    assert body["tasks"][1]["status"] == "pending"
    assert not llm.prompts
    branch.assert_not_awaited()
    saved = (await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))).json()
    assert saved["tasks"][0]["findings_artifact"] == artifact
    repeated = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert repeated.json()["tasks"][0]["findings_artifact"] == artifact
    other = await _seed()
    denied = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/review-findings", headers=_auth(other))
    assert denied.status_code == 403
    reviewed = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/review-findings", headers=_auth(seed))
    assert reviewed.status_code == 200, reviewed.text
    reviewed_body = reviewed.json()
    assert reviewed_body["tasks"][0]["findings_artifact"]["status"] == "reviewed"
    assert reviewed_body["tasks"][1]["status"] == "ready"
    assert reviewed_body["current_task_id"] == "T2"
    assert next(stage for stage in reviewed_body["stages"] if stage["key"] == "coding")["status"] == "running"
    duplicate = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/review-findings", headers=_auth(seed))
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_reviewed_inspection_and_code_proposal_can_run_downstream_agents(client: AsyncClient):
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
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed)
        )
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "coding_complete"
    assert completed.json()["tasks"][0]["findings_artifact"]["status"] == "reviewed"
    assert completed.json()["tasks"][1]["code_change"] is not None

    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert response.status_code == 200, response.text
    assert response.json()["post_change"]["status"] == "completed"
    impact_events = [
        event for event in response.json()["events"] if event["stage"] == "impact_analysis"
    ]
    assert impact_events[-1]["message"].startswith("Derived impact from 1 validated file change")


@pytest.mark.asyncio
async def test_concurrent_starts_reuse_one_persisted_run(client: AsyncClient):
    seed = await _seed()
    github, source = _patch_github()
    with github, source:
        first, second = await asyncio.gather(*[
            client.post("/api/v1/workflows", json={"repository_id": str(seed["repository"]), "issue_number": 5}, headers=_auth(seed))
            for _ in range(2)
        ])
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]


@pytest.mark.asyncio
async def test_regenerated_approved_plan_starts_new_bound_run_and_preserves_v1(client: AsyncClient):
    v1_tasks = [{**TASKS[0], "title": "V1 task snapshot"}]
    v2_tasks = [{**TASKS[0], "title": "V2 regenerated task snapshot"}, TASKS[1]]
    seed = await _seed(tasks=v1_tasks)

    first = await _start(client, seed, plan_id=seed["plan"], request_id=uuid4())
    assert first.status_code == 200, first.text
    v1_run = first.json()

    async with AsyncSessionLocal() as db:
        v1_plan = await db.get(EngineeringPlan, seed["plan"])
        v2_plan = EngineeringPlan(
            issue_id=v1_plan.issue_id,
            analysis_id=v1_plan.analysis_id,
            source_branch=v1_plan.source_branch,
            source_revision=v1_plan.source_revision,
            status="completed",
            approval_status="awaiting_approval",
            model_used="mock-v2",
            summary="Regenerated V2",
            approach="Use the regenerated task snapshot.",
            tasks=v2_tasks,
            testing_strategy=["Verify V2."],
            review_details=REVIEW_DETAILS,
        )
        db.add(v2_plan)
        await db.commit()
        await db.refresh(v2_plan)
        v2_plan_id = v2_plan.id

    blocked = await _start(client, seed, plan_id=v2_plan_id, request_id=uuid4())
    assert blocked.status_code == 400

    approved = await client.post(
        f"/api/v1/github/repositories/{seed['repository']}/issues/5/engineering-plan/{v2_plan_id}/approve",
        headers=_auth(seed),
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["id"] == str(v2_plan_id)
    assert approved.json()["approval_status"] == "approved"

    second = await _start(client, seed, plan_id=v2_plan_id, request_id=uuid4())
    assert second.status_code == 200, second.text
    v2_run = second.json()

    assert v2_run["id"] != v1_run["id"]
    assert v1_run["plan_id"] == str(seed["plan"])
    assert v2_run["plan_id"] == str(v2_plan_id)
    assert [task["title"] for task in v1_run["tasks"]] == ["V1 task snapshot"]
    assert [task["title"] for task in v2_run["tasks"]] == [
        "V2 regenerated task snapshot", "Add tests",
    ]

    repeated = await _start(client, seed, plan_id=v2_plan_id, request_id=uuid4())
    assert repeated.status_code == 200
    assert repeated.json()["id"] == v2_run["id"]

    restored_v1 = await client.get(f"/api/v1/workflows/{v1_run['id']}", headers=_auth(seed))
    assert restored_v1.status_code == 200
    assert restored_v1.json()["plan_id"] == str(seed["plan"])
    assert [task["title"] for task in restored_v1.json()["tasks"]] == ["V1 task snapshot"]

    async with AsyncSessionLocal() as db:
        saved_v1 = await db.get(WorkflowRun, v1_run["id"])
        saved_v2 = await db.get(WorkflowRun, v2_run["id"])
        assert saved_v1.issue_id == saved_v2.issue_id
        assert saved_v1.plan_id == seed["plan"]
        assert saved_v2.plan_id == v2_plan_id
        assert [task["title"] for task in saved_v1.tasks] == ["V1 task snapshot"]
        assert [task["title"] for task in saved_v2.tasks] == [
            "V2 regenerated task snapshot", "Add tests",
        ]

    stale_start = await _start(client, seed, plan_id=seed["plan"], request_id=uuid4())
    assert stale_start.status_code == 400
    assert stale_start.json()["error"]["code"] == "WORKFLOW_PLAN_NOT_APPROVED"


@pytest.mark.asyncio
async def test_legacy_inspection_repair_does_not_change_approved_plan(client: AsyncClient):
    original_tasks = [{**TASKS[0], "title": "Review existing Kotlin codebase and layout structure"}]
    seed = await _seed(tasks=original_tasks)
    run = await _start_verified(client, seed)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        stored.tasks[0].update(status="pending", agent="coding_agent", diagnostic={"code": "NON_CODE_TASK_UNSUPPORTED", "blocked": True, "retryable": False})
        flag_modified(stored, "tasks")
        await db.commit()
    repaired = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert repaired.status_code == 200
    assert repaired.json()["tasks"][0]["findings_artifact"]["status"] == "review_required"
    async with AsyncSessionLocal() as db:
        plan = await db.get(EngineeringPlan, seed["plan"])
        assert plan.tasks == original_tasks
        stored = await db.get(WorkflowRun, run["id"])
        stored.context["source_revision"] = "b" * 40
        flag_modified(stored, "context")
        await db.commit()
    stale = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/review-findings", headers=_auth(seed))
    assert stale.status_code == 400
    saved = (await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))).json()
    assert saved["tasks"][0]["status"] == "pending"
    await client.post(f"/api/v1/workflows/{run['id']}/cancel", headers=_auth(seed))
    cancelled = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/review-findings", headers=_auth(seed))
    assert cancelled.status_code == 400


@pytest.mark.asyncio
async def test_kotlin_multi_file_replacement_and_deletion_persist_trusted_diff(client: AsyncClient):
    originals = {"src/Age.kt": "fun minutes(days: Long): Long {\n    val unused = 0\n    return days * 24\n}\n", "src/Legacy.kt": "fun legacyMinutes(days: Long) = days * 24\n"}
    proposed = "fun minutes(days: Long): Long {\n    require(days >= 0)\n    return days * 24 * 60\n}\n"
    title = "Correct age minute calculation"
    seed = await _seed(tasks=[{**TASKS[0], "title": title, "description": "Reject negative days, convert days to minutes, and remove the obsolete helper."}])
    run = await _start_verified(client, seed)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        stored.tasks[0].update(related_files=list(originals), related_files_verified=True)
        stored.context["repository_understanding"]["relevant_files"] = [{"path": path, "role": "Age calculation", "reason": "Approved task", "relevance": "high", "confidence": .8} for path in originals]
        stored.context["task_snapshot_sha256"] = task_snapshot_digest(stored.tasks)
        flag_modified(stored, "tasks")
        flag_modified(stored, "context")
        await db.commit()
    class KotlinLLM(CodingLLM):
        async def generate_structured(self, *, response_model, **kwargs):
            return response_model.model_validate({"task_id": "T1", "summary": "Validate days and correct conversion.", "files": [{"path": "src/Age.kt", "action": "modify", "new_content": proposed, "explanation": "Reject negative days and convert to minutes."}, {"path": "src/Legacy.kt", "action": "delete", "new_content": None, "explanation": "Remove obsolete conversion."}], "requirement_evidence": [{"requirement": title, "paths": list(originals), "explanation": "Guard input and correct conversion; remove obsolete helper."}]})
    async def fetch(_self, owner, repo, path, ref, **kwargs):
        assert ref == "a" * 40
        return FetchedFile(path=path, text=originals[path], size=len(originals[path]))
    patches = _execution_patches(KotlinLLM())
    with patches[0], patches[1], patches[2], patch("app.services.workflow_service.RepositoryContentFetcher.get_file", new=fetch):
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 200
    task = response.json()["tasks"][0]
    assert task["status"] == "completed", response.json()["errors"]
    files = task["code_change"]["files"]
    assert files[0]["original_content"] == originals["src/Age.kt"]
    assert "-    val unused = 0" in files[0]["patch"]
    assert "+    require(days >= 0)" in files[0]["patch"]
    assert "+++ /dev/null" in files[1]["patch"]
    assert task["verification"]["proposal"] == "generated"
    assert task["verification"]["patch"] == "validated"
    assert task["verification"]["implementation_acceptance"] == "review_required"
    assert task["verification"]["tests"] == "not_run"
    assert task["verification"]["human_review"] == "pending"
    assert task["verification"]["source_revision"] == "a" * 40
    assert task["verification"]["model_used"] == "deterministic-coding"
    assert task["verification"]["validated_files"] == list(originals)
    assert task["verification"]["validation_warnings"] == []
    assert len(task["verification"]["task_snapshot_sha256"]) == 64
    saved = (await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))).json()
    assert saved["tasks"][0]["code_change"] == task["code_change"]
    assert saved["tasks"][0]["verification"] == task["verification"]


@pytest.mark.asyncio
async def test_start_request_id_reuses_saved_failure_without_another_provider_call(client: AsyncClient):
    seed = await _seed()
    request_id = str(uuid4())
    payload = {"repository_id": str(seed["repository"]), "issue_number": 5, "request_id": request_id}
    with patch("app.services.workflow_service.GitHubAccountClientService.create_client", side_effect=RuntimeError("test connection failure")) as factory:
        first = await client.post("/api/v1/workflows", json=payload, headers=_auth(seed))
        second = await client.post("/api/v1/workflows", json=payload, headers=_auth(seed))
    assert first.status_code == second.status_code == 200
    assert first.json()["status"] == "failed"
    assert first.json()["id"] == second.json()["id"]
    assert factory.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("title", ["Prepare design specifications", "Document implementation requirements"])
async def test_unspecified_specifications_persist_clarification_without_coding(client: AsyncClient, title):
    seed = await _seed(tasks=[{**TASKS[0], "title": title}])
    run = await _start_verified(client, seed)
    saved_task = run["tasks"][0]
    assert saved_task["agent"] == "clarification"
    assert saved_task["status"] == "pending"
    assert saved_task["diagnostic"]["blocked"] is True
    assert saved_task["code_change"] is None
    with patch("app.services.workflow_service.get_llm_client") as provider:
        response = await client.post(f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed))
    assert response.status_code == 409
    provider.assert_not_called()
    restored = (await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))).json()
    assert restored["tasks"][0]["diagnostic"] == saved_task["diagnostic"]
    assert restored["tasks"][0]["code_change"] is None


@pytest.mark.asyncio
async def test_cancellation_owns_late_provider_result(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    started, release = asyncio.Event(), asyncio.Event()
    llm = CodingLLM(wait_started=started, wait_release=release)
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2], patches[3]:
        execution = asyncio.create_task(client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        ))
        await asyncio.wait_for(started.wait(), timeout=5)
        cancelled = await client.post(
            f"/api/v1/workflows/{run['id']}/cancel", headers=_auth(seed)
        )
        release.set()
        late = await asyncio.wait_for(execution, timeout=10)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert late.status_code == 409
    restored = (await client.get(
        f"/api/v1/workflows/{run['id']}", headers=_auth(seed)
    )).json()
    assert restored["status"] == "cancelled"
    assert restored["tasks"][0]["code_change"] is None
    async with AsyncSessionLocal() as db:
        attempts = (await db.execute(
            select(WorkflowExecutionAttempt).where(
                WorkflowExecutionAttempt.run_id == run["id"]
            )
        )).scalars().all()
    assert [attempt.status for attempt in attempts] == ["cancelled"]


@pytest.mark.asyncio
async def test_expired_coding_lease_recovers_without_overwriting_history(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    async with AsyncSessionLocal() as db:
        stored = await db.get(WorkflowRun, run["id"])
        tasks = [dict(item) for item in stored.tasks]
        tasks[0]["status"] = "in_progress"
        stored.tasks = tasks
        stored.status = "running"
        flag_modified(stored, "tasks")
        db.add(WorkflowExecutionAttempt(
            run_id=stored.id,
            kind="coding",
            task_id="T1",
            owner_token=uuid4(),
            status="active",
            active_key="active",
            binding_digest="a" * 64,
            lease_expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
        ))
        await db.commit()

    llm = CodingLLM()
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2], patches[3]:
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "coding_complete"
    async with AsyncSessionLocal() as db:
        attempts = (await db.execute(
            select(WorkflowExecutionAttempt)
            .where(WorkflowExecutionAttempt.run_id == run["id"])
            .order_by(WorkflowExecutionAttempt.created_at)
        )).scalars().all()
    assert [attempt.status for attempt in attempts] == ["expired", "completed"]


@pytest.mark.asyncio
async def test_execution_request_id_is_idempotent_after_success(client: AsyncClient):
    seed = await _seed(tasks=[{**TASKS[0]}])
    run = await _start_verified(client, seed)
    request_id = str(uuid4())
    llm = CodingLLM()
    patches = _execution_patches(llm)
    with patches[0], patches[1], patches[2], patches[3]:
        first = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute",
            json={"request_id": request_id}, headers=_auth(seed),
        )
        second = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute",
            json={"request_id": request_id}, headers=_auth(seed),
        )
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert len(llm.prompts) == 1
