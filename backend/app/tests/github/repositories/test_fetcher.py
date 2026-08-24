from unittest.mock import AsyncMock

import httpx
import pytest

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

    client.get_pagination.return_value = PaginationInfo(
        next="https://api.github.com/user/repos?page=2",
        last="https://api.github.com/user/repos?page=4",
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