from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.database.session import AsyncSessionLocal
from app.models.user import User
from app.models.user_session import UserSession
from app.repositories.user_session_repository import UserSessionRepository
from app.services.session_service import (
    MAX_ACTIVE_SESSIONS_PER_USER,
    SessionService,
)


async def _create_user(db) -> User:
    user = User(
        email=f"session-{uuid4()}@example.com",
        username=f"session_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()
    return user


async def _tokens_for(db, user: User) -> set[str]:
    result = await db.execute(
        select(UserSession.refresh_token).where(
            UserSession.user_id == user.id
        )
    )
    return set(result.scalars().all())


@pytest.mark.asyncio
async def test_create_session_removes_expired_sessions_for_that_user() -> None:
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as db:
        user = await _create_user(db)
        repository = UserSessionRepository(db)

        await repository.create(
            user_id=user.id,
            refresh_token="expired-token",
            expires_at=now - timedelta(days=1),
        )
        await repository.create(
            user_id=user.id,
            refresh_token="still-valid-token",
            expires_at=now + timedelta(days=1),
        )

        new_session = await SessionService(db).create_session(str(user.id))

        tokens = await _tokens_for(db, user)

    assert "expired-token" not in tokens
    assert "still-valid-token" in tokens
    assert new_session.refresh_token in tokens


@pytest.mark.asyncio
async def test_create_session_caps_active_sessions_per_user() -> None:
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as db:
        user = await _create_user(db)
        repository = UserSessionRepository(db)

        for index in range(MAX_ACTIVE_SESSIONS_PER_USER + 3):
            await repository.create(
                user_id=user.id,
                refresh_token=f"active-{index}",
                expires_at=now + timedelta(days=1),
            )

        await SessionService(db).create_session(str(user.id))

        count = (
            await db.execute(
                select(func.count())
                .select_from(UserSession)
                .where(UserSession.user_id == user.id)
            )
        ).scalar_one()

    assert count == MAX_ACTIVE_SESSIONS_PER_USER


@pytest.mark.asyncio
async def test_create_session_never_touches_another_users_sessions() -> None:
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as db:
        first = await _create_user(db)
        second = await _create_user(db)
        repository = UserSessionRepository(db)

        await repository.create(
            user_id=second.id,
            refresh_token="second-expired",
            expires_at=now - timedelta(days=1),
        )
        await repository.create(
            user_id=second.id,
            refresh_token="second-active",
            expires_at=now + timedelta(days=1),
        )

        await SessionService(db).create_session(str(first.id))

        second_tokens = await _tokens_for(db, second)

    assert second_tokens == {"second-expired", "second-active"}
