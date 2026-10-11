from unittest.mock import AsyncMock

import pytest

from github.repositories.fetcher import RepositoryFetcher


@pytest.mark.asyncio
async def test_get_branch_uses_exact_url_encoded_branch_name():
    client = AsyncMock()
    client.get.return_value = {"name": "feature/nested"}
    fetcher = RepositoryFetcher(client)

    branch = await fetcher.get_branch(
        "owner", "repo", "feature/nested"
    )

    assert branch["name"] == "feature/nested"
    client.get.assert_awaited_once_with(
        "/repos/owner/repo/branches/feature%2Fnested"
    )
