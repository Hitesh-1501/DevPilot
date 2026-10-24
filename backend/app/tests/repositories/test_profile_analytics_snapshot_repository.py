from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.profile_analytics_snapshot import ProfileAnalyticsSnapshot
from app.models.user import User
from app.repositories.profile_analytics_snapshot_repository import (
    ProfileAnalyticsSnapshotRepository,
)


@pytest.mark.asyncio
async def test_snapshot_upsert_is_account_scoped_unique_and_durable():
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as db:
        user = User(
            email=f"profile-snapshot-{uuid4()}@example.com",
            username=f"profile_snapshot_{uuid4().hex[:8]}",
        )
        db.add(user)
        await db.flush()
        account = GitHubAccount(
            user_id=user.id,
            github_id=uuid4().int % 2_000_000_000,
            github_username=f"snapshot_{uuid4().hex[:8]}",
            access_token="fixture-token-never-saved-in-snapshot",
        )
        db.add(account)
        await db.flush()
        account_id = account.id
        repository = ProfileAnalyticsSnapshotRepository(db)
        first_payload = {"identity": {"username": account.github_username}}
        second_payload = {"identity": {"username": account.github_username}, "version": 2}

        await repository.upsert(
            account_id, period_days=30, source="github-profile-v1",
            payload=first_payload, is_partial=False, error_status=None,
            fetched_at=now, expires_at=now + timedelta(hours=1),
        )
        await repository.upsert(
            account_id, period_days=30, source="github-profile-v1",
            payload=second_payload, is_partial=True, error_status=None,
            fetched_at=now + timedelta(minutes=1),
            expires_at=now + timedelta(hours=1, minutes=1),
        )
        await db.commit()

        saved = await repository.get(account_id, period_days=30, source="github-profile-v1")
        count = await db.scalar(
            select(func.count(ProfileAnalyticsSnapshot.id)).where(
                ProfileAnalyticsSnapshot.github_account_id == account_id
            )
        )
        assert count == 1
        assert saved is not None
        assert saved.payload == second_payload
        assert saved.is_partial is True
        assert "fixture-token" not in str(saved.payload)

        retry_at = now + timedelta(minutes=7)
        await repository.mark_refresh_error(
            account_id, period_days=30, source="github-profile-v1",
            error_status="GITHUB_RATE_LIMITED", retry_at=retry_at,
        )
        await db.commit()
        db.expire_all()
        saved_after_error = await repository.get(
            account_id, period_days=30, source="github-profile-v1"
        )
        assert saved_after_error is not None
        assert saved_after_error.payload == second_payload
        assert saved_after_error.error_status == "GITHUB_RATE_LIMITED"
        assert saved_after_error.expires_at == retry_at

        await db.delete(user)
        await db.commit()
