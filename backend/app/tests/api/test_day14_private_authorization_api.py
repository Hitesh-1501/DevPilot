from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select

from app.core.config import settings
from app.core.security import create_access_token
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.private_ai_authorization import PrivateAIDataAuthorization
from app.models.repository import Repository
from app.models.user import User


async def _private_identity(db, label: str):
    user = User(
        email=f"day14-c1-{label}-{uuid4()}@example.com",
        username=f"day14_c1_{label}_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()
    account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"private_{label}_{uuid4().hex[:8]}",
        granted_scopes=["repo", "read:user"],
        connection_status="private_authorized",
    )
    db.add(account)
    await db.flush()
    repository = Repository(
        github_account_id=account.id,
        github_id=uuid4().int % 2_000_000_000,
        name=f"private-{label}",
        full_name=f"private-{label}/repository",
        owner=f"private-{label}",
        visibility="private",
        availability_status="available",
        default_branch="main",
        html_url=f"https://github.com/private-{label}/repository",
    )
    db.add(repository)
    await db.flush()
    await db.commit()
    return user, account, repository, create_access_token(str(user.id))


@pytest.mark.asyncio
async def test_private_disclosure_acceptance_is_persisted_and_idempotent(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "synthetic-test-key")
    async with AsyncSessionLocal() as db:
        user, _, repository, token = await _private_identity(db, "persist")
        headers = {"Authorization": f"Bearer {token}"}
        url = f"/api/v1/github/repositories/{repository.id}/ai-disclosure"

        before = await client.get(url, headers=headers)
        first = await client.post(url, headers=headers, json={"accepted": True})
        second = await client.post(url, headers=headers, json={"accepted": True})

        assert before.status_code == 200
        assert before.json()["required"] is True
        assert before.json()["accepted"] is False
        assert first.status_code == second.status_code == 200
        assert first.json()["authorization_id"] == second.json()["authorization_id"]
        count = await db.scalar(
            select(func.count(PrivateAIDataAuthorization.id)).where(
                PrivateAIDataAuthorization.user_id == user.id,
                PrivateAIDataAuthorization.repository_id == repository.id,
            )
        )
        assert count == 1


@pytest.mark.asyncio
async def test_private_authorization_cannot_cross_account_or_repository(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "synthetic-test-key")
    async with AsyncSessionLocal() as db:
        _, _, repository_a, token_a = await _private_identity(db, "owner-a")
        _, _, repository_b, token_b = await _private_identity(db, "owner-b")
        headers_a = {"Authorization": f"Bearer {token_a}"}
        headers_b = {"Authorization": f"Bearer {token_b}"}

        accepted_b = await client.post(
            f"/api/v1/github/repositories/{repository_b.id}/ai-disclosure",
            headers=headers_b,
            json={"accepted": True},
        )
        foreign_id = accepted_b.json()["authorization_id"]
        foreign_repository = await client.get(
            f"/api/v1/github/repositories/{repository_b.id}/ai-disclosure",
            headers=headers_a,
        )
        foreign_authorization = await client.post(
            f"/api/v1/github/repositories/{repository_a.id}/issues/1/analyze",
            headers=headers_a,
            json={"private_ai_authorization_id": foreign_id},
        )

        assert foreign_repository.status_code == 403
        assert foreign_repository.json()["error"]["code"] == "REPOSITORY_ACCESS_DENIED"
        assert repository_b.full_name not in foreign_repository.text
        assert foreign_authorization.status_code == 403
        assert foreign_authorization.json()["error"]["code"] == "PRIVATE_AI_AUTHORIZATION_INVALID"


@pytest.mark.asyncio
async def test_private_analysis_fails_before_provider_without_disclosure(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "synthetic-test-key")
    async with AsyncSessionLocal() as db:
        _, _, repository, token = await _private_identity(db, "missing")
        response = await client.post(
            f"/api/v1/github/repositories/{repository.id}/issues/1/analyze",
            headers={"Authorization": f"Bearer {token}"},
            json={},
        )

        assert response.status_code == 428
        assert response.json()["error"]["code"] == "PRIVATE_AI_DISCLOSURE_REQUIRED"
