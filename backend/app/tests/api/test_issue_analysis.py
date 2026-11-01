from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient

from ai.llm.mock_client import MockLLMClient
from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.repository import Repository
from app.services.source_identity_service import SourceIdentity
from app.models.user import User
from github.utils.pagination import PaginationInfo


class _FakeCommentPage:
    def __init__(self, comments):
        self.comments = comments
        self.pagination = PaginationInfo()


@pytest.fixture(autouse=True)
def _pin_deterministic_source_identity():
    with patch(
        "app.api.v1.issues.SourceIdentityService.resolve",
        new=AsyncMock(
            return_value=SourceIdentity(
                branch="main",
                revision="a" * 40,
                configured=False,
            )
        ),
    ):
        yield


async def _create_synced_issue(db):
    user = User(
        email=f"analysis-api-{uuid4()}@example.com",
        username=f"analysis_api_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_analysis_api_{uuid4().hex[:8]}",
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
        body="Steps to reproduce...",
        state="open",
        html_url=f"{repository.html_url}/issues/3",
        labels=["bug"],
    )
    db.add(issue)
    await db.flush()

    await db.commit()

    token = create_access_token(str(user.id))

    return repository, issue, token


@pytest.mark.asyncio
async def test_analyze_requires_authentication(client: AsyncClient):
    response = await client.post(
        f"/api/v1/github/repositories/{uuid4()}/issues/1/analyze"
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_analyze_404s_when_issue_not_synced(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            repository, _, token = await _create_synced_issue(db)

            with patch(
                "app.api.v1.issues.GitHubAccountClientService"
            ) as mock_client_service:
                mock_client_service.create_client.return_value = (
                    AsyncMock()
                )

                response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    "/issues/999999/analyze",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"] == "ISSUE_NOT_FOUND"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_analyze_runs_the_mock_agent_and_persists_result(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, token = (
                await _create_synced_issue(db)
            )

            with (
                patch(
                    "app.api.v1.issues.GitHubAccountClientService"
                ) as mock_client_service,
                patch(
                    "app.api.v1.issues.IssueFetcher"
                ) as mock_fetcher_class,
                patch(
                    "app.services.issue_analysis_service.get_llm_client",
                    return_value=MockLLMClient(),
                ),
            ):
                mock_client_service.create_client.return_value = (
                    AsyncMock()
                )

                mock_fetcher = AsyncMock()
                mock_fetcher.list_issue_comments.return_value = (
                    _FakeCommentPage(
                        [
                            {
                                "id": 1,
                                "body": "Can repro.",
                                "user": {"login": "hubot"},
                            }
                        ]
                    )
                )
                mock_fetcher_class.return_value = mock_fetcher

                response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/analyze",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 200

            data = response.json()
            assert data["issue_id"] == str(issue.id)
            assert data["status"] == "completed"
            assert data["model_used"] == "mock"
            assert data["problem_summary"]
            assert data["severity"] in {
                "low",
                "medium",
                "high",
                "critical",
            }
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_analyze_proceeds_when_comments_fetch_fails(
    client: AsyncClient,
    caplog: pytest.LogCaptureFixture,
):
    """Comments are best-effort — a GitHub error shouldn't block analysis."""

    async with AsyncSessionLocal() as db:
        try:
            repository, issue, token = (
                await _create_synced_issue(db)
            )

            with (
                patch(
                    "app.api.v1.issues.GitHubAccountClientService"
                ) as mock_client_service,
                patch(
                    "app.api.v1.issues.IssueFetcher"
                ) as mock_fetcher_class,
                patch(
                    "app.services.issue_analysis_service.get_llm_client",
                    return_value=MockLLMClient(),
                ),
            ):
                mock_client_service.create_client.return_value = (
                    AsyncMock()
                )

                mock_fetcher = AsyncMock()
                sentinel = "PRIVATE_COMMENT_TOKEN_SENTINEL"
                mock_fetcher.list_issue_comments.side_effect = RuntimeError(sentinel)
                mock_fetcher_class.return_value = mock_fetcher

                response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/analyze",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 200
            assert response.json()["status"] == "completed"
            assert response.json()["model_used"] == "mock"
            assert sentinel not in response.text
            assert sentinel not in caplog.text
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_get_latest_analysis_404s_when_none_exist(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, token = (
                await _create_synced_issue(db)
            )

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/analysis",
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
async def test_get_latest_and_list_analyses_after_analyzing_twice(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, token = (
                await _create_synced_issue(db)
            )

            with (
                patch(
                    "app.api.v1.issues.GitHubAccountClientService"
                ) as mock_client_service,
                patch(
                    "app.api.v1.issues.IssueFetcher"
                ) as mock_fetcher_class,
                patch(
                    "app.services.issue_analysis_service.get_llm_client",
                    return_value=MockLLMClient(),
                ),
            ):
                mock_client_service.create_client.return_value = (
                    AsyncMock()
                )

                mock_fetcher = AsyncMock()
                mock_fetcher.list_issue_comments.return_value = (
                    _FakeCommentPage([])
                )
                mock_fetcher_class.return_value = mock_fetcher

                first = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/analyze",
                    headers={"Authorization": f"Bearer {token}"},
                )

                second = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    f"/issues/{issue.number}/analyze",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert first.status_code == 200
            assert second.status_code == 200

            latest_response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/analysis",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert latest_response.status_code == 200
            assert (
                latest_response.json()["id"] == second.json()["id"]
            )

            history_response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                f"/issues/{issue.number}/analyses",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert history_response.status_code == 200

            history = history_response.json()["analyses"]

            assert len(history) == 2
            assert history[0]["id"] == second.json()["id"]
            assert history[1]["id"] == first.json()["id"]
        finally:
            await db.rollback()
