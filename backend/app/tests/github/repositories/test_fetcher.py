from unittest.mock import AsyncMock, Mock
from xmlrpc import client
import httpx
import pytest

from app.core.config import settings
from app.services.github_account_client_service import GitHubAccountClientService
from app.models.github_account import GitHubAccount
from github.repositories.fetcher import RepositoryFetcher
from github.utils.exceptions import GitHubError
from github.utils.pagination import PaginationInfo


@pytest.mark.asyncio
async def test_list_user_repositories_returns_repository_page() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {
                "id": 123,
                "name": "DevPilot",
                "full_name": "Hitesh-1501/DevPilot",
            }
        ],
        headers={
            "Link": (
                '<https://api.github.com/user/repos?page=2>; rel="next", '
                '<https://api.github.com/user/repos?page=4>; rel="last"'
            )
        },
    )

    client.get_response.return_value = response

    client.get_pagination = Mock(
        return_value=PaginationInfo(
            next="https://api.github.com/user/repos?page=2",
            last="https://api.github.com/user/repos?page=4",
        )
    )
    fetcher = RepositoryFetcher(client)

    result = await fetcher.list_user_repositories(
        page=1,
        per_page=30,
    )

    client.get_response.assert_awaited_once_with(
        "/user/repos",
        params={
            "page": 1,
            "per_page": 30,
            "visibility": "all",
            "affiliation": "owner,collaborator,organization_member",
        },
    )

    assert len(result.repositories) == 1
    assert result.repositories[0]["name"] == "DevPilot"

    assert result.pagination.has_next is True
    assert result.pagination.next == (
        "https://api.github.com/user/repos?page=2"
    )


@pytest.mark.asyncio
async def test_get_repository() -> None:
    client = AsyncMock()

    client.get.return_value = {
        "id": 123,
        "name": "DevPilot",
        "full_name": "Hitesh-1501/DevPilot",
        "private": False,
        "default_branch": "main",
    }

    fetcher = RepositoryFetcher(client)

    repository = await fetcher.get_repository(
        "Hitesh-1501",
        "DevPilot",
    )

    client.get.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot"
    )

    assert repository["id"] == 123
    assert repository["name"] == "DevPilot"
    assert repository["full_name"] == (
        "Hitesh-1501/DevPilot"
    )


@pytest.mark.asyncio
async def test_get_repository_rejects_empty_owner() -> None:
    client = AsyncMock()

    fetcher = RepositoryFetcher(client)

    with pytest.raises(
        ValueError,
        match="Repository owner is required",
    ):
        await fetcher.get_repository(
            "",
            "DevPilot",
        )

    client.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_repository_rejects_empty_repo() -> None:
    client = AsyncMock()

    fetcher = RepositoryFetcher(client)

    with pytest.raises(
        ValueError,
        match="Repository name is required",
    ):
        await fetcher.get_repository(
            "Hitesh-1501",
            "",
        )

    client.get.assert_not_awaited()


@pytest.mark.live_github
@pytest.mark.asyncio
async def test_get_repository_integration() -> None:
    github_account = GitHubAccount(
        user_id="test-user-id",
        github_id=123456789,
        github_username="testuser",
        access_token=settings.GITHUB_TEST_ACCESS_TOKEN,
    )

    async with GitHubAccountClientService.create_client(
        github_account
    ) as github:
        fetcher = RepositoryFetcher(github)

        repository = await fetcher.get_repository(
            "Hitesh-1501",
            "DevPilot",
        )

    assert isinstance(repository, dict)
    assert "id" in repository
    assert "name" in repository
    assert "full_name" in repository


@pytest.mark.asyncio
async def test_search_repositories() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json={
            "total_count": 100,
            "incomplete_results": False,
            "items": [
                {
                    "id": 123,
                    "name": "DevPilot",
                    "full_name": "Hitesh-1501/DevPilot",
                }
            ],
        },
        headers={
            "Link": (
                '<https://api.github.com/search/repositories'
                '?q=DevPilot&page=2>; rel="next", '
                '<https://api.github.com/search/repositories'
                '?q=DevPilot&page=4>; rel="last"'
            )
        },
    )

    client.get_response.return_value = response

    client.get_pagination = Mock(
        return_value=PaginationInfo(
            next=(
                "https://api.github.com/search/repositories"
                "?q=DevPilot&page=2"
            ),
            last=(
                "https://api.github.com/search/repositories"
                "?q=DevPilot&page=4"
            ),
        )
    )
    fetcher = RepositoryFetcher(client)

    result = await fetcher.search_repositories(
        "DevPilot",
        page=1,
        per_page=30,
    )

    client.get_response.assert_awaited_once_with(
        "/search/repositories",
        params={
            "q": "DevPilot",
            "page": 1,
            "per_page": 30,
        },
    )

    assert result.total_count == 100
    assert result.incomplete_results is False

    assert len(result.repositories) == 1
    assert result.repositories[0]["name"] == "DevPilot"

    assert result.pagination.has_next is True
    assert result.pagination.has_previous is False

@pytest.mark.asyncio
async def test_search_repositories_rejects_empty_query() -> None:
    client = AsyncMock()

    fetcher = RepositoryFetcher(client)

    with pytest.raises(
        ValueError,
        match="Repository search query is required",
    ):
        await fetcher.search_repositories("")

    client.get_response.assert_not_awaited()

@pytest.mark.asyncio
async def test_search_repositories_rejects_whitespace_query() -> None:
    client = AsyncMock()

    fetcher = RepositoryFetcher(client)

    with pytest.raises(
        ValueError,
        match="Repository search query is required",
    ):
        await fetcher.search_repositories("   ")

    client.get_response.assert_not_awaited()


@pytest.mark.asyncio
async def test_search_repositories_passes_pagination_parameters() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json={
            "total_count": 50,
            "incomplete_results": False,
            "items": [],
        },
    )

    client.get_response.return_value = response

    client.get_pagination = Mock(
        return_value=PaginationInfo()
    )

    fetcher = RepositoryFetcher(client)

    await fetcher.search_repositories(
        "kotlin",
        page=3,
        per_page=20,
    )

    client.get_response.assert_awaited_once_with(
        "/search/repositories",
        params={
            "q": "kotlin",
            "page": 3,
            "per_page": 20,
        },
    )


@pytest.mark.live_github
@pytest.mark.asyncio
async def test_search_repositories_integration() -> None:
    github_account = GitHubAccount(
        user_id="test-user-id",
        github_id=123456789,
        github_username="testuser",
        access_token=settings.GITHUB_TEST_ACCESS_TOKEN,
    )

    async with GitHubAccountClientService.create_client(
        github_account
    ) as github:
        fetcher = RepositoryFetcher(github)

        result = await fetcher.search_repositories(
            "kotlin",
            page=1,
            per_page=10,
        )

    assert result.total_count >= 0
    assert isinstance(
        result.incomplete_results,
        bool,
    )

    assert isinstance(
        result.repositories,
        list,
    )

    for repository in result.repositories:
        assert "id" in repository
        assert "name" in repository
        assert "full_name" in repository


@pytest.mark.asyncio
async def test_get_repository_root_contents() -> None:
        client = AsyncMock()
        client.get.return_value = []

        fetcher = RepositoryFetcher(client)

        result = await fetcher.get_contents(
            "Hitesh-1501",
            "DevPilot",
        )

        client.get.assert_awaited_once_with(
            "/repos/Hitesh-1501/DevPilot/contents",
            params=None,
        )

        assert result == []


@pytest.mark.asyncio
async def test_get_file_contents() -> None:
        client = AsyncMock()
        client.get.return_value = {
            "type": "file",
            "name": "README.md",
        }

        fetcher = RepositoryFetcher(client)

        result = await fetcher.get_contents(
            "Hitesh-1501",
            "DevPilot",
            path="README.md",
        )

        client.get.assert_awaited_once_with(
            "/repos/Hitesh-1501/DevPilot/contents/README.md",
            params=None,
        )

        assert result["type"] == "file"

@pytest.mark.asyncio
async def test_get_directory_contents() -> None:
        client = AsyncMock()
        client.get.return_value = [
            {
                "type": "file",
                "name": "MainActivity.kt",
            }
        ]

        fetcher = RepositoryFetcher(client)

        result = await fetcher.get_contents(
            "Hitesh-1501",
            "DevPilot",
            path="app/src",
        )

        client.get.assert_awaited_once_with(
            "/repos/Hitesh-1501/DevPilot/contents/app/src",
            params=None,
        )

        assert isinstance(result, list)


@pytest.mark.asyncio
async def test_get_contents_encodes_path() -> None:
        client = AsyncMock()
        client.get.return_value = {}

        fetcher = RepositoryFetcher(client)

        await fetcher.get_contents(
            "Hitesh-1501",
            "DevPilot",
            path="docs/My Project/readme.md",
        )

        client.get.assert_awaited_once_with(
            "/repos/Hitesh-1501/DevPilot/contents/"
            "docs/My%20Project/readme.md",
            params=None,
        )


@pytest.mark.asyncio
async def test_get_contents_with_ref() -> None:
        client = AsyncMock()
        client.get.return_value = {}

        fetcher = RepositoryFetcher(client)

        await fetcher.get_contents(
            "Hitesh-1501",
            "DevPilot",
            path="README.md",
            ref="develop",
        )

        client.get.assert_awaited_once_with(
            "/repos/Hitesh-1501/DevPilot/contents/README.md",
            params={"ref": "develop"},
        )

    
@pytest.mark.asyncio
async def test_get_contents_rejects_empty_ref() -> None:
        client = AsyncMock()
        fetcher = RepositoryFetcher(client)

        with pytest.raises(
            ValueError,
            match="Repository ref cannot be empty",
        ):
            await fetcher.get_contents(
                "Hitesh-1501",
                "DevPilot",
                path="README.md",
                ref="   ",
            )

        client.get.assert_not_awaited()


@pytest.mark.live_github
@pytest.mark.asyncio
async def test_get_repository_contents_integration() -> None:
        github_account = GitHubAccount(
            user_id="test-user-id",
            github_id=123456789,
            github_username="testuser",
            access_token=settings.GITHUB_TEST_ACCESS_TOKEN,
        )

        async with GitHubAccountClientService.create_client(
            github_account
        ) as github:
            fetcher = RepositoryFetcher(github)

            result = await fetcher.get_contents(
                "Hitesh-1501",
                "DevPilot",
                path="README.md",
            )

        assert isinstance(result, dict)
        assert result["type"] == "file"
        assert result["name"] == "README.md"
        

@pytest.mark.asyncio
async def test_list_branches() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {
                "name": "main",
                "commit": {
                    "sha": "abc123",
                },
                "protected": False,
            },
            {
                "name": "develop",
                "commit": {
                    "sha": "def456",
                },
                "protected": True,
            },
        ],
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = RepositoryFetcher(client)

    result = await fetcher.list_branches(
        "Hitesh-1501",
        "DevPilot",
    )

    client.get_response.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/branches",
        params={
            "page": 1,
            "per_page": 30,
        },
    )

    assert len(result.branches) == 2
    assert result.branches[0]["name"] == "main"
    assert result.branches[1]["name"] == "develop"


@pytest.mark.asyncio
async def test_list_branches_passes_pagination_parameters() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
         json=[
            {
                "name": "main",
                "commit": {
                    "sha": "abc123",
                },
                "protected": False,
            }
        ],
        headers={
            "Link": (
                '<https://api.github.com/repos/'
                'Hitesh-1501/DevPilot/branches?page=2>; rel="next", '
                '<https://api.github.com/repos/'
                'Hitesh-1501/DevPilot/branches?page=5>; rel="last"'
            )
        },
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = RepositoryFetcher(client)

    await fetcher.list_branches(
        "Hitesh-1501",
        "DevPilot",
        page=3,
        per_page=20,
    )

    client.get_response.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/branches",
        params={
            "page": 3,
            "per_page": 20,
        },
    )

@pytest.mark.live_github
@pytest.mark.asyncio
async def test_list_branches_integration() -> None:
    github_account = GitHubAccount(
        user_id="test-user-id",
        github_id=123456789,
        github_username="testuser",
        access_token=settings.GITHUB_TEST_ACCESS_TOKEN,
    )

    async with GitHubAccountClientService.create_client(
        github_account
    ) as github:
        fetcher = RepositoryFetcher(github)

        result = await fetcher.list_branches(
            "Hitesh-1501",
            "DevPilot",
        )

    assert isinstance(result.branches, list)
    assert result.pagination is not None

    for branch in result.branches:
        assert "name" in branch
        assert "commit" in branch


@pytest.mark.asyncio
async def test_get_repository_permissions() -> None:
    client = AsyncMock()

    client.get.return_value = {
        "id": 123,
        "name": "DevPilot",
        "permissions": {
            "pull": True,
            "push": True,
            "admin": False,
        },
    }

    fetcher = RepositoryFetcher(client)

    result = await fetcher.get_repository_permissions(
        "Hitesh-1501",
        "DevPilot",
    )

    assert result.pull is True
    assert result.push is True
    assert result.admin is False


@pytest.mark.asyncio
async def test_repository_permissions_read_only() -> None:
    client = AsyncMock()
    fetcher = RepositoryFetcher(client)

    fetcher.get_repository = AsyncMock(
        return_value={
            "permissions": {
                "pull": True,
                "push": False,
                "admin": False,
            },
        }
    )

    result = await fetcher.get_repository_permissions(
        "owner",
        "repo",
    )

    assert result.pull is True
    assert result.push is False
    assert result.admin is False

@pytest.mark.asyncio
async def test_repository_permissions_admin() -> None:
    client = AsyncMock()
    fetcher = RepositoryFetcher(client)

    fetcher.get_repository = AsyncMock(
        return_value={
            "permissions": {
                "pull": True,
                "push": True,
                "admin": True,
            },
        }
    )

    result = await fetcher.get_repository_permissions(
        "owner",
        "repo",
    )

    assert result.pull is True
    assert result.push is True
    assert result.admin is True


@pytest.mark.asyncio
async def test_repository_permissions_missing() -> None:
    client = AsyncMock()
    fetcher = RepositoryFetcher(client)

    fetcher.get_repository = AsyncMock(
        return_value={
            "id": 123,
            "name": "DevPilot",
        }
    )

    with pytest.raises(GitHubError, match="Repository response does not contain permissions"):
        await fetcher.get_repository_permissions(
            "owner",
            "repo",
        )
        
@pytest.mark.live_github
@pytest.mark.asyncio
async def test_get_repository_permissions_integration() -> None:
    github_account = GitHubAccount(
        user_id="test-user-id",
        github_id=123456789,
        github_username="testuser",
        access_token=settings.GITHUB_TEST_ACCESS_TOKEN,
    )

    async with GitHubAccountClientService.create_client(
        github_account
    ) as github:
        fetcher = RepositoryFetcher(github)

        permissions = (
            await fetcher.get_repository_permissions(
                "Hitesh-1501",
                "DevPilot",
            )
        )

    assert isinstance(permissions.pull, bool)
    assert isinstance(permissions.push, bool)
    assert isinstance(permissions.admin, bool)
