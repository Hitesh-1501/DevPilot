from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.database.session import AsyncSessionLocal
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.repositories.user_session_repository import UserSessionRepository


@pytest.mark.asyncio
async def test_user_repository_operations():
    test_email = f"repo-test-{uuid4()}@example.com"
    test_username = f"repo_test_{uuid4().hex[:8]}"

    async with AsyncSessionLocal() as db:
        try:
            user = User(
                email=test_email,
                username=test_username,
            )

            db.add(user)
            await db.flush()

            # UserRepository uses static methods,
            # so the database session is passed explicitly.
            found_by_email = await UserRepository.get_by_email(
                db,
                test_email,
            )

            assert found_by_email is not None
            assert found_by_email.id == user.id

            found_by_id = await UserRepository.get_by_id(
                db,
                user.id,
            )

            assert found_by_id is not None
            assert found_by_id.email == test_email

            login_time = datetime.now(timezone.utc)

            updated_user = await UserRepository.update_last_login(
                db,
                user,
                login_time,
            )

            assert updated_user.last_login is not None

            await db.delete(user)
            await db.commit()

        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_user_session_repository_operations():
    test_email = f"session-test-{uuid4()}@example.com"
    test_username = f"session_test_{uuid4().hex[:8]}"
    refresh_token = f"test-refresh-{uuid4()}"

    async with AsyncSessionLocal() as db:
        try:
            user = User(
                email=test_email,
                username=test_username,
            )

            db.add(user)
            await db.flush()

            # UserSessionRepository uses an instance-based pattern.
            session_repository = UserSessionRepository(db)

            expires_at = datetime.now(timezone.utc) + timedelta(days=7)

            session = await session_repository.create(
                user_id=user.id,
                refresh_token=refresh_token,
                expires_at=expires_at,
            )

            assert session.id is not None
            assert session.user_id == user.id

            found_session = (
                await session_repository.get_by_refresh_token(
                    refresh_token,
                )
            )

            assert found_session is not None
            assert found_session.id == session.id

            found_by_id = await session_repository.get_by_id(
                session.id,
            )

            assert found_by_id is not None
            assert found_by_id.id == session.id

            await session_repository.delete(
                found_session,
            )

            await db.delete(user)
            await db.commit()

        except Exception:
            await db.rollback()
            raise