import pytest

from app.models.github_account import GitHubAccount
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)
from app.core.config import settings



@pytest.mark.live_github
@pytest.mark.asyncio
async def test_github_account_access_token_can_call_github():
    github_account = GitHubAccount(
        user_id="test-user-id",
        github_id=123456789,
        github_username="testuser",
        access_token=settings.GITHUB_TEST_ACCESS_TOKEN,
    )

    async with GitHubAccountClientService.create_client(
        github_account
    ) as github:
        user = await github.get("/user")

    assert isinstance(user, dict)
    assert "id" in user
    assert "login" in user
