import pytest

from app.core.config import settings
from github.utils.client import GitHubClient


@pytest.mark.live_github
@pytest.mark.asyncio
async def test_get_authenticated_user() -> None:
    if not settings.GITHUB_TEST_ACCESS_TOKEN:
        pytest.skip(
            "GITHUB_ACCESS_TOKEN is not configured."
        )

    async with GitHubClient(
        settings.GITHUB_TEST_ACCESS_TOKEN
    ) as github:
        user = await github.get("/user")

    assert isinstance(user, dict)
    assert "id" in user
    assert "login" in user
