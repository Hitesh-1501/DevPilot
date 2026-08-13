from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.user import User
from app.repositories.github_account_repository import (
    GitHubAccountRepository,
)
from app.repositories.user_repository import UserRepository
from app.repositories.user_session_repository import (
    UserSessionRepository,
)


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

            session_repository = UserSessionRepository(db)

            expires_at = (
                datetime.now(timezone.utc)
                + timedelta(days=7)
            )

            session = await session_repository.create(
                user_id=user.id,
                refresh_token=refresh_token,
                expires_at=expires_at,
            )

            assert session.id is not None
            assert session.user_id == user.id
            assert session.refresh_token == refresh_token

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


@pytest.mark.asyncio
async def test_github_account_repository_operations():
    test_email = f"github-test-{uuid4()}@example.com"
    test_username = f"github_test_{uuid4().hex[:8]}"

    async with AsyncSessionLocal() as db:
        try:
            user = User(
                email=test_email,
                username=test_username,
            )

            db.add(user)
            await db.flush()

            repository = GitHubAccountRepository(db)

            github_id = uuid4().int % 2_000_000_000
            github_username = f"github_test_{uuid4().hex[:8]}"
            access_token = f"test-token-{uuid4()}"

            account = await repository.create(
                user_id=user.id,
                github_id=github_id,
                github_username=github_username,
                access_token=access_token,
                avatar_url="https://github.com/test.png",
            )

            assert account.id is not None
            assert account.user_id == user.id
            assert account.github_id == github_id
            assert account.github_username == github_username
            assert account.access_token == access_token

            found_by_github_id = await repository.get_by_github_id(
                github_id,
            )

            assert found_by_github_id is not None
            assert found_by_github_id.id == account.id

            found_by_user_id = await repository.get_by_user_id(
                user.id,
            )

            assert found_by_user_id is not None
            assert found_by_user_id.id == account.id

            updated_account = await repository.update(
                account,
                github_username="updated_github_user",
                access_token="updated-test-token",
                avatar_url="https://github.com/updated.png",
            )

            assert (
                updated_account.github_username
                == "updated_github_user"
            )
            assert (
                updated_account.access_token
                == "updated-test-token"
            )
            assert (
                updated_account.avatar_url
                == "https://github.com/updated.png"
            )

            await repository.delete(updated_account)

            await db.delete(user)
            await db.commit()

        except Exception:
            await db.rollback()
            raise
