from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient

from ai.llm.base import LLMClient
from app.tests.plan_fixtures import REVIEW_DETAILS
from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import AnalysisStatus, IssueAnalysis
from app.models.repository import Repository
from app.models.user import User


@pytest.fixture(autouse=True)
def _provide_pinned_repository_tree():
    github_client = AsyncMock()
    with (
        patch(
            "app.api.v1.issues.GitHubAccountClientService.create_client",
            return_value=github_client,
        ),
        patch(
            "app.api.v1.issues.RepositoryTreeFetcher.list_paths",
            new=AsyncMock(return_value=(["src/upload.py"], False)),
        ),
    ):
        yield


class _FakeLLMClient(LLMClient):
    def __init__(self):
        self.calls = 0

    @property
    def model_name(self) -> str:
        return "fake-model"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        self.calls += 1
        review_details = {
            **REVIEW_DETAILS,
            "required_files": [
                {**file, "relevance": "high"}
                for file in REVIEW_DETAILS["required_files"]
            ],
        }
        return response_model.model_validate(
            {
                "review_details": review_details,
                "summary": "Fix it.",
                "approach": "Stream instead of buffering.",
                "tasks": [
                    {
                        "id": "T1",
                        "title": "Do the fix",
                        "description": "Details.",
                        "type": "backend",
                        "priority": "high",
                        "dependencies": [],
                        "estimated_complexity": "medium",
                        "proposed_files": ["src/upload.py"],
                    }
                ],
                "testing_strategy": ["Save a large file."],
            }
        )


async def _create_issue_with_analysis(db, *, analysis_status=AnalysisStatus.COMPLETED):
    user = User(
        email=f"plan-api-{uuid4()}@example.com",
        username=f"plan_api_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_plan_api_{uuid4().hex[:8]}",
        access_token=f"test-token-{uuid4()}",
        avatar_url="https://github.com/test.png",
    )
    db.add(github_account)
    await db.flush()

    repository = Repository(
        github_account_id=github_account.id,
        github_id=uuid4().int % 2_000_000_000,
        name=f"test-repo-{uuid4().hex[:8]}",
        full_name=f"test-user/test-repo-{uuid4().hex[:8]}",
        owner="test-user",
        visibility="public",
        default_branch="main",
        html_url="https://github.com/test-user/test-repo",
    )
    db.add(repository)
    await db.flush()

    issue = Issue(
        repository_id=repository.id,
        github_id=uuid4().int % 2_000_000_000,
        number=3,
        title="Something broke",
        body="Steps...",
        state="open",
        html_url=f"{repository.html_url}/issues/3",
        labels=["bug"],
    )
    db.add(issue)
    await db.flush()

    analysis = IssueAnalysis(
        issue_id=issue.id,
        status=analysis_status.value,
        model_used="mock",
        problem_summary="Summary" if analysis_status == AnalysisStatus.COMPLETED else None,
        possible_cause="Cause" if analysis_status == AnalysisStatus.COMPLETED else None,
        severity="high" if analysis_status == AnalysisStatus.COMPLETED else None,
        affected_areas=[],
        recommendations=[],
        source_branch="main",
        source_revision="a" * 40,
    )
    db.add(analysis)
    await db.flush()

    await db.commit()

    token = create_access_token(str(user.id))

    return repository, issue, analysis, token


@pytest.mark.asyncio
async def test_generate_plan_requires_authentication(client: AsyncClient):
    response = await client.post(
        f"/api/v1/github/repositories/{uuid4()}/issues/1/engineering-plan"
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_generate_plan_404s_when_no_analysis_exists(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            user = User(
                email=f"plan-noanalysis-{uuid4()}@example.com",
                username=f"plan_noanalysis_{uuid4().hex[:8]}",
            )
            db.add(user)
            await db.flush()

            github_account = GitHubAccount(
                user_id=user.id,
                github_id=uuid4().int % 2_000_000_000,
                github_username=f"github_noanalysis_{uuid4().hex[:8]}",
                access_token=f"test-token-{uuid4()}",
                avatar_url="https://github.com/test.png",
            )
            db.add(github_account)
            await db.flush()

            repository = Repository(
                github_account_id=github_account.id,
                github_id=uuid4().int % 2_000_000_000,
                name=f"test-repo-{uuid4().hex[:8]}",
                full_name=f"test-user/test-repo-{uuid4().hex[:8]}",
                owner="test-user",
                visibility="public",
                default_branch="main",
                html_url="https://github.com/test-user/test-repo",
            )
            db.add(repository)
            await db.flush()

            issue = Issue(
                repository_id=repository.id,
                github_id=uuid4().int % 2_000_000_000,
                number=1,
                title="No analysis yet",
                state="open",
                html_url=f"{repository.html_url}/issues/1",
                labels=[],
            )
            db.add(issue)
            await db.flush()
            await db.commit()

            token = create_access_token(str(user.id))

            response = await client.post(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"]
                == "ISSUE_ANALYSIS_NOT_FOUND"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_generate_plan_400s_when_latest_analysis_did_not_complete(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, _, token = (
                await _create_issue_with_analysis(
                    db, analysis_status=AnalysisStatus.FAILED
                )
            )

            response = await client.post(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 400
            assert (
                response.json()["error"]["code"]
                == "ISSUE_ANALYSIS_NOT_COMPLETED"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_generate_plan_from_latest_analysis(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )

            fake_client = _FakeLLMClient()
            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=fake_client,
            ):
                response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 200

            data = response.json()
            assert data["issue_id"] == str(issue.id)
            assert data["analysis_id"] == str(analysis.id)
            assert data["status"] == "completed"
            assert data["model_used"] == "fake-model"
            assert len(data["tasks"]) == 1
            assert data["tasks"][0]["id"] == "T1"
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_generate_plan_with_explicit_analysis_id(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )

            fake_client = _FakeLLMClient()
            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=fake_client,
            ):
                response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                    params={"analysis_id": str(analysis.id)},
                )

            assert response.status_code == 200
            assert response.json()["analysis_id"] == str(analysis.id)
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_generate_plan_404s_for_analysis_id_from_another_issue(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, _, token = (
                await _create_issue_with_analysis(db)
            )
            _, _, other_analysis, _ = (
                await _create_issue_with_analysis(db)
            )

            response = await client.post(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan",
                headers={"Authorization": f"Bearer {token}"},
                params={"analysis_id": str(other_analysis.id)},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"]
                == "ISSUE_ANALYSIS_NOT_FOUND"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_get_latest_plan_404s_when_none_exist(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, _, token = (
                await _create_issue_with_analysis(db)
            )

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"]
                == "ENGINEERING_PLAN_NOT_FOUND"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_regenerating_a_plan_creates_new_history_entry(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )

            fake_client = _FakeLLMClient()
            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=fake_client,
            ):
                first = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                )
                second = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                    params={"regenerate": "true"},
                )

            assert first.status_code == 200
            assert second.status_code == 200
            assert first.json()["id"] != second.json()["id"]
            assert fake_client.calls == 2

            latest_response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert latest_response.json()["id"] == second.json()["id"]

            history_response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plans",
                headers={"Authorization": f"Bearer {token}"},
            )
            history = history_response.json()["plans"]
            assert len(history) == 2
            assert history[0]["id"] == second.json()["id"]
            assert history[1]["id"] == first.json()["id"]
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_repeated_generation_without_regenerate_returns_saved_plan(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, _, token = await _create_issue_with_analysis(db)
            fake_client = _FakeLLMClient()
            url = (
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan"
            )
            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=fake_client,
            ):
                first = await client.post(
                    url, headers={"Authorization": f"Bearer {token}"}
                )
                reopened = await client.post(
                    url, headers={"Authorization": f"Bearer {token}"}
                )
                history = await client.get(
                    url + "s", headers={"Authorization": f"Bearer {token}"}
                )

            assert first.status_code == 200
            assert reopened.status_code == 200
            assert reopened.json()["id"] == first.json()["id"]
            assert reopened.json()["tasks"][0]["proposed_files"] == ["src/upload.py"]
            assert reopened.json()["review_details"]["required_files"][0]["action"] == "modify"
            assert reopened.json()["review_details"]["required_files"][0]["relevance"] == "high"
            assert fake_client.calls == 1
            assert len(history.json()["plans"]) == 1
        finally:
            await db.rollback()

@pytest.mark.asyncio
async def test_new_plan_is_awaiting_approval_in_the_api_response(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )

            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=_FakeLLMClient(),
            ):
                response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.json()["approval_status"] == "awaiting_approval"
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_approve_plan(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )

            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=_FakeLLMClient(),
            ):
                generate_response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                )

            plan_id = generate_response.json()["id"]

            approve_response = await client.post(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan/{plan_id}/approve",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert approve_response.status_code == 200
            assert approve_response.json()["approval_status"] == "approved"
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_reject_plan(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )

            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=_FakeLLMClient(),
            ):
                generate_response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                )

            plan_id = generate_response.json()["id"]

            reject_response = await client.post(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan/{plan_id}/reject",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert reject_response.status_code == 200
            assert reject_response.json()["approval_status"] == "rejected"

            # The underlying plan content is untouched by rejection.
            assert reject_response.json()["summary"] == generate_response.json()["summary"]

            # The issue itself is still there, unaffected.
            issue_response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert issue_response.status_code == 200
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_cannot_approve_a_plan_twice(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )

            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=_FakeLLMClient(),
            ):
                generate_response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {token}"},
                )

            plan_id = generate_response.json()["id"]
            approve_url = (
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/engineering-plan/{plan_id}/approve"
            )

            first = await client.post(
                approve_url, headers={"Authorization": f"Bearer {token}"}
            )
            second = await client.post(
                approve_url, headers={"Authorization": f"Bearer {token}"}
            )

            assert first.status_code == 200
            assert second.status_code == 400
            assert (
                second.json()["error"]["code"]
                == "ENGINEERING_PLAN_NOT_DECIDABLE"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_approve_404s_for_a_plan_id_from_another_issue(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis, token = (
                await _create_issue_with_analysis(db)
            )
            other_repository, other_issue, other_analysis, other_token = (
                await _create_issue_with_analysis(db)
            )

            with patch(
                "app.services.engineering_plan_service.get_llm_client",
                return_value=_FakeLLMClient(),
            ):
                other_plan_response = await client.post(
                    f"/api/v1/github/repositories/{other_repository.id}"
                    f"/issues/{other_issue.number}/engineering-plan",
                    headers={"Authorization": f"Bearer {other_token}"},
                )

            other_plan_id = other_plan_response.json()["id"]

            response = await client.post(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}"
                f"/engineering-plan/{other_plan_id}/approve",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"]
                == "ENGINEERING_PLAN_NOT_FOUND"
            )
        finally:
            await db.rollback()
