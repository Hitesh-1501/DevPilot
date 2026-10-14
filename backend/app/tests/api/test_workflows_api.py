import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.orm.attributes import flag_modified

from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.engineering_plan import EngineeringPlan
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.repository import Repository
from app.models.user import User
from app.models.workflow import WorkflowRun
from app.tests.plan_fixtures import REVIEW_DETAILS
from ai.agents.coding_agent.schemas import CodeChangeResult
from ai.agents.post_change_schemas import (
    DocumentationAgentOutput,
    ReviewAgentOutput,
    TestCommandResult as CommandResult,
    TestingResult as AgentTestingResult,
)
from ai.llm.base import LLMClient, LLMGenerationError
from github.repositories.contents import FetchedFile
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


async def _seed(approval="approved", plan_status="completed", tasks=None):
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
            approach="A", tasks=tasks or TASKS, testing_strategy=["Check it."],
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


async def _start(client: AsyncClient, seed, files=None):
    client_patch, tree_patch = _patch_github(files)

    with client_patch, tree_patch:
        return await client.post(
            "/api/v1/workflows",
            json={"repository_id": str(seed["repository"]), "issue_number": 5},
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
                       "new_content": self.new_content or FILES.get(self.path, "export const fixed = true;\n") + "\n// validated proposal\n",
                       "patch": None, "original_content": None}],
            "risk_notes": "Review the login flow.", "dependencies_added": [],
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
              return_value={"name": "devpilot/issue-5-publication", "status": "proposed", "created": False,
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
    assert task["branch"]["status"] == "proposed"
    assert task["code_change"]["files"][0]["original_content"] == FILES[AUTH_FORM]
    assert "--- a/src/components/AuthForm.tsx" in task["code_change"]["files"][0]["patch"]
    assert FILES[AUTH_FORM] in llm.prompts[0]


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
    assert {stage["key"]: stage["status"] for stage in first.json()["stages"]}["coding"] == "pending"

    second_llm = CodingLLM(
        task_id="T2",
        new_content=FILES[AUTH_FORM] + "\n// validated proposal\n// follow-up proposal\n",
    )
    patches = _execution_patches(second_llm)
    with patches[0], patches[1], patches[2], patches[3]:
        second = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed))
    assert second.status_code == 200
    assert "// validated proposal" in second_llm.prompts[0]
    assert second.json()["status"] == "completed"
    assert {stage["key"]: stage["status"] for stage in second.json()["stages"]}["coding"] == "completed"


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

    fetched = await client.get(f"/api/v1/workflows/{run['id']}", headers=_auth(seed))
    assert fetched.status_code == 200
    assert fetched.json()["post_change"] == result

    # Successful results are idempotent and do not need the provider again.
    again = await client.post(
        f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
    )
    assert again.status_code == 200
    assert again.json()["post_change"] == result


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
    )
    with (
        patch("app.services.workflow_service.settings.TEST_RUNNER_ENABLED", True),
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
    execute.assert_called_once()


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
    assert "provider credential detail" not in failed.text

    with patch("app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()):
        retried = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert retried.status_code == 200
    assert retried.json()["post_change"]["status"] == "completed"
    assert all(not item.startswith("post_change:") for item in retried.json()["errors"])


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
        flag_modified(stored, "tasks")
        await db.commit()

    first_patches = _execution_patches(CodingLLM())
    with first_patches[0], first_patches[1], first_patches[2], first_patches[3]:
        first = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute", headers=_auth(seed)
        )
    assert first.status_code == 200

    second_patches = _execution_patches(CodingLLM(
        task_id="T2",
        new_content=FILES[AUTH_FORM] + "\n// validated proposal\n// test coverage proposal\n",
    ))
    with second_patches[0], second_patches[1], second_patches[2], second_patches[3]:
        second = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T2/execute", headers=_auth(seed)
        )
    assert second.status_code == 200
    body = second.json()
    assert body["status"] == "completed"
    assert body["tasks"][1]["agent"] == "coding_agent"
