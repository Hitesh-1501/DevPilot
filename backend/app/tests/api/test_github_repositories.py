from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.security.github_token_cipher import GitHubTokenEncryptionError
from github.utils.pagination import PaginationInfo


class _FakeRepositoryPage:
    def __init__(self, repositories, has_next=False):
        self.repositories = repositories
        self.pagination = PaginationInfo(
            next="https://api.github.com/next" if has_next else None,
        )


async def _create_connected_account(db):
    """Create a user with a connected (but repo-less) GitHub account."""

    user = User(
        email=f"repos-api-{uuid4()}@example.com",
        username=f"repos_api_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_repos_api_{uuid4().hex[:8]}",
        access_token=f"test-token-{uuid4()}",
        avatar_url="https://github.com/test.png",
    )
    db.add(github_account)
    await db.flush()

    await db.commit()

    token = create_access_token(str(user.id))

    return user, github_account, token


@pytest.mark.asyncio
async def test_list_repositories_requires_authentication(
    client: AsyncClient,
):
    response = await client.get("/api/v1/github/repositories")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_repositories_requires_connected_account(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            user = User(
                email=f"repos-404-{uuid4()}@example.com",
                username=f"repos_404_{uuid4().hex[:8]}",
            )
            db.add(user)
            await db.flush()
            await db.commit()

            token = create_access_token(str(user.id))

            response = await client.get(
                "/api/v1/github/repositories",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 404
            assert (
                response.json()["error"]["code"]
                == "GITHUB_ACCOUNT_NOT_CONNECTED"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_sync_persists_credential_migration_recovery_state(client: AsyncClient):
    async with AsyncSessionLocal() as db:
        try:
            _, github_account, token = await _create_connected_account(db)

            with patch(
                "app.api.v1.github.GitHubAccountClientService.create_client",
                side_effect=GitHubTokenEncryptionError(
                    "This legacy GitHub connection must be securely migrated or reconnected before repository access.",
                    code="GITHUB_CREDENTIAL_MIGRATION_REQUIRED",
                    status_code=409,
                ),
            ):
                response = await client.post(
                    "/api/v1/github/repositories/sync",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 409
            assert response.json()["error"]["code"] == "GITHUB_CREDENTIAL_MIGRATION_REQUIRED"
            await db.refresh(github_account)
            assert github_account.connection_status == "reconnect_required"
            assert github_account.last_sync_status == "failed"
            assert github_account.last_sync_error_category == "credential_migration"
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_list_repositories_reads_from_database_not_github(
    client: AsyncClient,
):
    """The list endpoint must never call GitHub — only read local data."""

    async with AsyncSessionLocal() as db:
        try:
            _, github_account, token = (
                await _create_connected_account(db)
            )

            db.add(
                Repository(
                    github_account_id=github_account.id,
                    github_id=uuid4().int % 2_000_000_000,
                    name="already-synced-repo",
                    full_name="test-user/already-synced-repo",
                    owner="test-user",
                    visibility="private",
                    default_branch="main",
                    html_url=(
                        "https://github.com/test-user/"
                        "already-synced-repo"
                    ),
                )
            )
            await db.commit()

            with patch(
                "app.api.v1.github.GitHubAccountClientService"
            ) as mock_client_service:
                response = await client.get(
                    "/api/v1/github/repositories",
                    headers={"Authorization": f"Bearer {token}"},
                )

                # The whole point of the DB-first design: listing
                # repositories must not touch the GitHub client at all.
                mock_client_service.create_client.assert_not_called()

            assert response.status_code == 200

            data = response.json()
            assert data["pagination"]["total_count"] == 1
            assert data["repositories"][0]["name"] == (
                "already-synced-repo"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_list_repositories_search_and_pagination(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, github_account, token = (
                await _create_connected_account(db)
            )

            for name in ["frontend-app", "backend-api", "docs-site"]:
                db.add(
                    Repository(
                        github_account_id=github_account.id,
                        github_id=uuid4().int % 2_000_000_000,
                        name=name,
                        full_name=f"test-user/{name}",
                        owner="test-user",
                        visibility="private",
                        default_branch="main",
                        html_url=f"https://github.com/test-user/{name}",
                    )
                )
            await db.commit()

            response = await client.get(
                "/api/v1/github/repositories",
                headers={"Authorization": f"Bearer {token}"},
                params={"search": "api"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["pagination"]["total_count"] == 1
            assert data["repositories"][0]["name"] == "backend-api"

            page_response = await client.get(
                "/api/v1/github/repositories",
                headers={"Authorization": f"Bearer {token}"},
                params={"page": 1, "per_page": 2},
            )

            page_data = page_response.json()
            assert page_data["pagination"]["total_count"] == 3
            assert len(page_data["repositories"]) == 2
            assert page_data["pagination"]["has_next"] is True
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_list_repositories_filters_visibility_and_language(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, github_account, token = await _create_connected_account(db)
            for name, visibility, language in [
                ("public-python", "public", "Python"),
                ("private-python", "private", "Python"),
                ("public-typescript", "public", "TypeScript"),
            ]:
                db.add(Repository(
                    github_account_id=github_account.id,
                    github_id=uuid4().int % 2_000_000_000,
                    name=name,
                    full_name=f"test-user/{name}",
                    owner="test-user",
                    visibility=visibility,
                    default_branch="main",
                    html_url=f"https://github.com/test-user/{name}",
                    language=language,
                ))
            await db.commit()

            response = await client.get(
                "/api/v1/github/repositories",
                headers={"Authorization": f"Bearer {token}"},
                params={"visibility": "public", "language": "python"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["pagination"]["total_count"] == 1
            assert data["repositories"][0]["name"] == "public-python"
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_get_repository_returns_owned_repository(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, github_account, token = await _create_connected_account(db)
            repository = Repository(
                github_account_id=github_account.id,
                github_id=uuid4().int % 2_000_000_000,
                name="detail-repository",
                full_name="test-user/detail-repository",
                owner="test-user",
                visibility="private",
                default_branch="main",
                html_url="https://github.com/test-user/detail-repository",
                language="Python",
            )
            db.add(repository)
            await db.commit()

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert response.status_code == 200
            assert response.json()["full_name"] == (
                "test-user/detail-repository"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_get_repository_rejects_foreign_owner(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, owner_account, _ = await _create_connected_account(db)
            _, _, other_token = await _create_connected_account(db)
            repository = Repository(
                github_account_id=owner_account.id,
                github_id=uuid4().int % 2_000_000_000,
                name="private-repository",
                full_name="owner/private-repository",
                owner="owner",
                visibility="private",
                default_branch="main",
                html_url="https://github.com/owner/private-repository",
            )
            db.add(repository)
            await db.commit()

            response = await client.get(
                f"/api/v1/github/repositories/{repository.id}",
                headers={"Authorization": f"Bearer {other_token}"},
            )

            assert response.status_code == 403
            assert response.json()["error"]["code"] == (
                "REPOSITORY_ACCESS_DENIED"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_sync_repositories_upserts_from_github(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, token = await _create_connected_account(db)

            fake_page = _FakeRepositoryPage(
                repositories=[
                    {
                        "id": uuid4().int % 2_000_000_000,
                        "name": "synced-from-github",
                        "full_name": "test-user/synced-from-github",
                        "description": None,
                        "owner": {"login": "test-user"},
                        "private": True,
                        "default_branch": "main",
                        "html_url": (
                            "https://github.com/test-user/"
                            "synced-from-github"
                        ),
                        "language": "TypeScript",
                        "updated_at": "2026-10-13T08:30:00Z",
                    }
                ],
                has_next=False,
            )

            with (
                patch(
                    "app.api.v1.github.GitHubAccountClientService"
                ) as mock_client_service,
                patch(
                    "app.api.v1.github.RepositoryFetcher"
                ) as mock_fetcher_class,
            ):
                mock_github_client = AsyncMock()
                mock_client_service.create_client.return_value = (
                    mock_github_client
                )

                mock_fetcher = AsyncMock()
                mock_fetcher.list_user_repositories.return_value = (
                    fake_page
                )
                mock_fetcher_class.return_value = mock_fetcher

                response = await client.post(
                    "/api/v1/github/repositories/sync",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 200

            data = response.json()
            assert data["synced_count"] == 1
            assert data["pages_fetched"] == 1

            list_response = await client.get(
                "/api/v1/github/repositories",
                headers={"Authorization": f"Bearer {token}"},
            )

            assert list_response.status_code == 200
            list_data = list_response.json()
            assert list_data["pagination"]["total_count"] == 1
            assert list_data["repositories"][0]["name"] == (
                "synced-from-github"
            )
            assert list_data["repositories"][0]["github_updated_at"] == (
                "2026-10-13T08:30:00Z"
            )
        finally:
            await db.rollback()


@pytest.mark.asyncio
async def test_sync_repositories_paginates_until_exhausted(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        try:
            _, _, token = await _create_connected_account(db)

            def _fake_repo(n: int) -> dict:
                return {
                    "id": uuid4().int % 2_000_000_000,
                    "name": f"repo-{n}",
                    "full_name": f"test-user/repo-{n}",
                    "description": None,
                    "owner": {"login": "test-user"},
                    "private": False,
                    "default_branch": "main",
                    "html_url": f"https://github.com/test-user/repo-{n}",
                    "language": None,
                }

            pages = [
                _FakeRepositoryPage([_fake_repo(1)], has_next=True),
                _FakeRepositoryPage([_fake_repo(2)], has_next=True),
                _FakeRepositoryPage([_fake_repo(3)], has_next=False),
            ]

            with (
                patch(
                    "app.api.v1.github.GitHubAccountClientService"
                ) as mock_client_service,
                patch(
                    "app.api.v1.github.RepositoryFetcher"
                ) as mock_fetcher_class,
            ):
                mock_client_service.create_client.return_value = (
                    AsyncMock()
                )

                mock_fetcher = AsyncMock()
                mock_fetcher.list_user_repositories.side_effect = pages
                mock_fetcher_class.return_value = mock_fetcher

                response = await client.post(
                    "/api/v1/github/repositories/sync",
                    headers={"Authorization": f"Bearer {token}"},
                )

            assert response.status_code == 200

            data = response.json()
            assert data["synced_count"] == 3
            assert data["pages_fetched"] == 3
        finally:
            await db.rollback()
