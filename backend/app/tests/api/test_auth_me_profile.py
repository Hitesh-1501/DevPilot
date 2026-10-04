from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.main import app
from app.models.github_account import GitHubAccount
from app.models.project_configuration import ProjectConfiguration
from app.models.repository import Repository
from app.models.user import User


async def _get_me(user: User):
    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        return await client.get(
            "/api/v1/auth/me",
            headers={
                "Authorization": f"Bearer {create_access_token(str(user.id))}"
            },
        )


@pytest.mark.asyncio
async def test_me_returns_username_and_onboarding_not_completed() -> None:
    async with AsyncSessionLocal() as db:
        user = User(
            email=f"me-{uuid4()}@example.com",
            username=f"me_{uuid4().hex[:8]}",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    response = await _get_me(user)

    assert response.status_code == 200

    body = response.json()

    assert body["username"] == user.username
    # `name` used to be permanently null; it now mirrors the username.
    assert body["name"] == user.username
    assert body["onboarding_completed"] is False


@pytest.mark.asyncio
async def test_me_reports_onboarding_completed_once_configuration_saved() -> None:
    async with AsyncSessionLocal() as db:
        user = User(
            email=f"me-{uuid4()}@example.com",
            username=f"me_{uuid4().hex[:8]}",
        )
        db.add(user)
        await db.flush()

        account = GitHubAccount(
            user_id=user.id,
            github_id=uuid4().int % 2_000_000_000,
            github_username=f"gh_{uuid4().hex[:8]}",
            access_token=f"test-token-{uuid4()}",
        )
        db.add(account)
        await db.flush()

        repository = Repository(
            github_account_id=account.id,
            github_id=uuid4().int % 2_000_000_000,
            name="repo",
            full_name="owner/repo",
            owner="owner",
            visibility="private",
            default_branch="main",
            html_url="https://github.com/owner/repo",
        )
        db.add(repository)
        await db.flush()

        db.add(
            ProjectConfiguration(
                repository_id=repository.id,
                configured_branch="main",
                ai_analysis_enabled=True,
                automatic_issue_analysis_enabled=True,
                draft_pull_requests_enabled=True,
            )
        )
        await db.commit()
        await db.refresh(user)

    response = await _get_me(user)

    assert response.status_code == 200
    assert response.json()["onboarding_completed"] is True


@pytest.mark.asyncio
async def test_me_onboarding_is_per_user() -> None:
    """Another user's saved configuration must not count for me."""

    async with AsyncSessionLocal() as db:
        owner = User(
            email=f"owner-{uuid4()}@example.com",
            username=f"owner_{uuid4().hex[:8]}",
        )
        other = User(
            email=f"other-{uuid4()}@example.com",
            username=f"other_{uuid4().hex[:8]}",
        )
        db.add_all([owner, other])
        await db.flush()

        account = GitHubAccount(
            user_id=owner.id,
            github_id=uuid4().int % 2_000_000_000,
            github_username=f"gh_{uuid4().hex[:8]}",
            access_token=f"test-token-{uuid4()}",
        )
        db.add(account)
        await db.flush()

        repository = Repository(
            github_account_id=account.id,
            github_id=uuid4().int % 2_000_000_000,
            name="repo",
            full_name="owner/repo",
            owner="owner",
            visibility="private",
            default_branch="main",
            html_url="https://github.com/owner/repo",
        )
        db.add(repository)
        await db.flush()

        db.add(
            ProjectConfiguration(
                repository_id=repository.id,
                configured_branch="main",
                ai_analysis_enabled=True,
                automatic_issue_analysis_enabled=True,
                draft_pull_requests_enabled=True,
            )
        )
        await db.commit()
        await db.refresh(other)

    response = await _get_me(other)

    assert response.status_code == 200
    assert response.json()["onboarding_completed"] is False
