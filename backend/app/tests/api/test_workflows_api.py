from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.engineering_plan import EngineeringPlan
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.repository import Repository
from app.models.user import User
from app.tests.plan_fixtures import REVIEW_DETAILS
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
        "id": "T1", "title": "Stream uploads", "description": "Do it.",
        "type": "backend", "priority": "high", "dependencies": [],
        "estimated_complexity": "small",
    },
    {
        "id": "T2", "title": "Add tests", "description": "Cover it.",
        "type": "testing", "priority": "medium", "dependencies": ["T1"],
        "estimated_complexity": "small",
    },
]


async def _seed(approval="approved", plan_status="completed"):
    async with AsyncSessionLocal() as db:
        user = User(email=f"wf-{uuid4()}@example.com", username=f"wf_{uuid4().hex[:8]}")
        db.add(user)
        await db.flush()

        account = GitHubAccount(
            user_id=user.id,
            github_id=uuid4().int % 2_000_000_000,
            github_username=f"gh_{uuid4().hex[:8]}",
            access_token=f"test-token-{uuid4()}",
        )
        db.add(account)
        await db.flush()

        repository = Repository(
            github_account_id=account.id,
            github_id=uuid4().int % 2_000_000_000,
            name="shop", full_name="acme/shop", owner="acme",
            visibility="private", default_branch="main",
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
            problem_summary="Summary", possible_cause="Cause", severity="high",
            affected_areas=["upload"], recommendations=[],
        )
        db.add(analysis)
        await db.flush()

        plan = EngineeringPlan(
            issue_id=issue.id, analysis_id=analysis.id, status=plan_status,
            approval_status=approval, model_used="mock", summary="S",
            approach="A", tasks=TASKS, testing_strategy=["Check it."],
            review_details=REVIEW_DETAILS,
        )
        db.add(plan)
        await db.commit()

        return {
            "repository": repository.id,
            "plan": plan.id,
            "token": create_access_token(str(user.id)),
        }


def _auth(seed):
    return {"Authorization": f"Bearer {seed['token']}"}


UPLOAD_FILES = {"backend/app/upload.py": "def upload():\n    return 1\n", "README.md": "# shop"}


def _patch_github(files=None):
    client = MagicMock()
    client.close = AsyncMock()

    return (
        patch(
            "app.services.workflow_service.GitHubAccountClientService.create_client",
            return_value=client,
        ),
        patch(
            "app.services.workflow_service.GitHubRepositorySource",
            side_effect=lambda _client: FakeSource(files or UPLOAD_FILES),
        ),
    )


async def _start(client: AsyncClient, seed, files=None):
    client_patch, tree_patch = _patch_github(files)

    with client_patch, tree_patch:
        return await client.post(
            "/api/v1/workflows",
            json={"repository_id": str(seed["repository"]), "issue_number": 5},
            headers=_auth(seed),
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
    assert body["current_task_id"] == "T1"
    assert [t["id"] for t in body["tasks"]] == ["T1", "T2"]
    assert body["tasks"][0]["status"] == "ready"
    assert body["repository_understanding"]["total_files"] == 2

    stages = {s["key"]: s["status"] for s in body["stages"]}
    assert stages["plan_approval"] == "completed"
    assert stages["coordinator"] == "completed"
    assert stages["coding"] == "pending"
    assert body["events"][-1]["stage"] == "coordinator"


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
