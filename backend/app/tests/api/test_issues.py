from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.repository import Repository
from app.models.user import User
from github.utils.pagination import PaginationInfo


class _FakeIssuePage:
    def __init__(self, issues, has_next=False):
        self.issues = issues
        self.pagination = PaginationInfo(
            next="https://api.github.com/next" if has_next else None,
        )


async def _create_authenticated_repository(db):
    """Create a user + connected GitHub account + owned repository."""

    user = User(
        email=f"issues-api-{uuid4()}@example.com",
        username=f"issues_api_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_issues_api_{uuid4().hex[:8]}",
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

    await db.commit()

    token = create_access_token(str(user.id))

    return user, github_account, repository, token


@pytest.mark.asyncio
async def test_list_issues_requires_authentication(
    client: AsyncClient,
):
    response = await client.get(
        f"/api/v1/github/repositories/{uuid4()}/issues"
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_issues_repository_not_found(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            user = User(
                email=f"issues-404-{uuid4()}@example.com",
                username=f"issues_404_{uuid4().hex[:8]}",
            )
            db.add(user)
            await db.flush()
            await db.commit()

            token = create_access_token(str(user.id))

            response = await client.get(
                f"/api/v1/github/repositories/{uuid4()}/issues",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"]
                == "GITHUB_ACCOUNT_NOT_CONNECTED"
            )

            await db.delete(user)
            await db.commit()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_list_issues_rejects_non_owner(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, repository, _ = (
                await _create_authenticated_repository(db)
            )

            other_user = User(
                email=f"other-{uuid4()}@example.com",
                username=f"other_{uuid4().hex[:8]}",
            )
            db.add(other_user)
            await db.flush()
            await db.commit()

            other_token = create_access_token(str(other_user.id))

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}/issues",
                headers={"Authorization": f"Bearer {other_token}"},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"]
                == "GITHUB_ACCOUNT_NOT_CONNECTED"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_list_issues_returns_synced_issues(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, repository, token = (
                await _create_authenticated_repository(db)
            )

            db.add(
                Issue(
                    repository_id=repository.id,
                    github_id=uuid4().int % 2_000_000_000,
                    number=1,
                    title="Open bug",
                    state="open",
                    html_url=f"{repository.html_url}/issues/1",
                    labels=["bug"],
                )
            )
            db.add(
                Issue(
                    repository_id=repository.id,
                    github_id=uuid4().int % 2_000_000_000,
                    number=2,
                    title="Closed bug",
                    state="closed",
                    html_url=f"{repository.html_url}/issues/2",
                    labels=[],
                )
            )
            await db.commit()

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}/issues",
                headers={"Authorization": f"Bearer {token}"},
                params={"state": "open"},
            )

            assert response.status_code == 200

            data = response.json()

            assert len(data["issues"]) == 1
            assert data["issues"][0]["number"] == 1
            assert data["pagination"]["total_count"] == 1
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_list_account_issues_filters_paginates_and_isolates_owners(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, owned_repository, token = (
                await _create_authenticated_repository(db)
            )
            _, _, foreign_repository, _ = (
                await _create_authenticated_repository(db)
            )
            db.add_all(
                [
                    Issue(
                        repository_id=owned_repository.id,
                        github_id=uuid4().int % 2_000_000_000,
                        number=1,
                        title="Critical owned bug",
                        state="open",
                        html_url=f"{owned_repository.html_url}/issues/1",
                        labels=["priority:critical"],
                    ),
                    Issue(
                        repository_id=owned_repository.id,
                        github_id=uuid4().int % 2_000_000_000,
                        number=2,
                        title="Ordinary owned bug",
                        state="open",
                        html_url=f"{owned_repository.html_url}/issues/2",
                        labels=["bug"],
                    ),
                    Issue(
                        repository_id=foreign_repository.id,
                        github_id=uuid4().int % 2_000_000_000,
                        number=3,
                        title="Critical foreign bug",
                        state="open",
                        html_url=f"{foreign_repository.html_url}/issues/3",
                        labels=["critical"],
                    ),
                ]
            )
            await db.commit()

            response = await client.get(
                "/api/v1/github/issues",
                headers={"Authorization": f"Bearer {token}"},
                params={
                    "state": "open",
                    "search": "bug",
                    "priority": "critical",
                    "page": 1,
                    "per_page": 1,
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert data["pagination"]["total_count"] == 1
            assert len(data["issues"]) == 1
            assert data["issues"][0]["repository_id"] == str(
                owned_repository.id
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_get_issue_not_found_suggests_sync(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, repository, token = (
                await _create_authenticated_repository(db)
            )

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                "/issues/999",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"] == "ISSUE_NOT_FOUND"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_get_issue_returns_synced_issue(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, repository, token = (
                await _create_authenticated_repository(db)
            )

            db.add(
                Issue(
                    repository_id=repository.id,
                    github_id=uuid4().int % 2_000_000_000,
                    number=5,
                    title="Some issue",
                    state="open",
                    html_url=f"{repository.html_url}/issues/5",
                    labels=[],
                )
            )
            await db.commit()

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}"
                "/issues/5",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 200
            assert response.json()["number"] == 5
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_sync_issues_upserts_from_github(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, github_account, repository, token = (
                await _create_authenticated_repository(db)
            )

            fake_page = _FakeIssuePage(
                issues=[
                    {
                        "id": uuid4().int % 2_000_000_000,
                        "number": 1,
                        "title": "Synced from GitHub",
                        "state": "open",
                        "html_url": f"{repository.html_url}/issues/1",
                        "comments": 0,
                        "user": {"login": "octocat"},
                        "labels": [],
                        "created_at": "2024-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:00:00Z",
                        "closed_at": None,
                    }
                ],
                has_next=False,
            )

            with (
                patch(
                    "app.api.v1.issues.GitHubAccountClientService"
                ) as mock_client_service,
                patch(
                    "app.api.v1.issues.IssueFetcher"
                ) as mock_fetcher_class,
            ):
                mock_github_client = AsyncMock()
                mock_client_service.create_client.return_value = (
                    mock_github_client
                )

                mock_fetcher = AsyncMock()
                mock_fetcher.list_repository_issues.return_value = (
                    fake_page
                )
                mock_fetcher_class.return_value = mock_fetcher

                response = await client.post(
                    f"/api/v1/github/repositories/{repository.id}"
                    "/issues/sync",
                    headers={"Authorization": f"Bearer {token}"},
                )

                mock_client_service.create_client.assert_called_once()
                called_account = (
                    mock_client_service.create_client.call_args.args[0]
                )
                assert called_account.id == github_account.id
                assert called_account.user_id == github_account.user_id

            assert response.status_code == 200

            data = response.json()
            assert data["synced_count"] == 1
            assert data["pages_fetched"] == 1

            list_response = await client.get(
                f"/api/v1/github/repositories/{repository.id}/issues",
                headers={"Authorization": f"Bearer {token}"},
                params={"state": "all"},
            )

            assert list_response.status_code == 200
            assert (
                list_response.json()["pagination"]["total_count"] == 1
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_list_issue_comments_reads_through_github(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, repository, token = (
                await _create_authenticated_repository(db)
            )

            class _FakeCommentPage:
                def __init__(self):
                    self.comments = [
                        {
                            "id": 1,
                            "body": "Can you share logs?",
                            "user": {"login": "octocat"},
                            "html_url": "https://github.com/c/1",
                            "created_at": "2024-01-01T00:00:00Z",
                            "updated_at": "2024-01-01T00:00:00Z",
                        }
                    ]
                    self.pagination = PaginationInfo()

            with (
                patch(
                    "app.api.v1.issues.GitHubAccountClientService"
                ) as mock_client_service,
                patch(
                    "app.api.v1.issues.IssueFetcher"
                ) as mock_fetcher_class,
            ):
                mock_github_client = AsyncMock()
                mock_client_service.create_client.return_value = (
                    mock_github_client
                )

                mock_fetcher = AsyncMock()
                mock_fetcher.list_issue_comments.return_value = (
                    _FakeCommentPage()
                )
                mock_fetcher_class.return_value = mock_fetcher

                response = await client.get(
                    f"/api/v1/github/repositories/{repository.id}"
                    "/issues/5/comments",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 200

            data = response.json()
            assert len(data["comments"]) == 1
            assert data["comments"][0]["author_login"] == "octocat"
        finally:
            await db.rollback()
