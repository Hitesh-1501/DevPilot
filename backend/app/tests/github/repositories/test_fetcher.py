from unittest.mock import AsyncMock, Mock
from xmlrpc import client
import httpx
import pytest

from app.core.config import settings
from app.services.github_account_client_service import GitHubAccountClientService
from app.models.github_account import GitHubAccount
from github.repositories.fetcher import RepositoryFetcher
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