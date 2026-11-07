
import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.services.repository_sync_service import RepositorySyncService


@pytest.mark.asyncio
async def test_repository_sync_creates_repository():
    async with AsyncSessionLocal() as db:
        try:
            # Create user
            user = User(
                email=f"sync-test-{uuid4()}@example.com",
                username=f"sync_test_{uuid4().hex[:8]}",
            )

            db.add(user)
            await db.flush()

            # Create GitHub account
            github_account = GitHubAccount(
                user_id=user.id,
                github_id=uuid4().int % 2_000_000_000,
                github_username=f"github_sync_{uuid4().hex[:8]}",
                access_token=f"sync-token-{uuid4()}",
                avatar_url="https://github.com/test.png",
            )

            db.add(github_account)
            await db.flush()

            github_repository_id = uuid4().int % 2_000_000_000


            github_repository = {
                "id": github_repository_id,
                "name": "AIExpenseTracker",
                "full_name": "Hitesh-1501/AIExpenseTracker",
                "description": "Test repository",
                "private": False,
                "owner": {
                    "login": "Hitesh-1501",
                },
                "default_branch": "master",
                "html_url": (
                    "https://github.com/"
                    "Hitesh-1501/AIExpenseTracker"
                ),
                "language": "Kotlin",
                "updated_at": "2026-10-13T08:30:00Z",
            }

            service = RepositorySyncService(db)

            repository = await service.sync_repository(
                github_account_id=github_account.id,
                github_repository=github_repository,
            )

            assert repository.id is not None
            assert repository.github_account_id == github_account.id
            assert repository.github_id == github_repository_id
            assert repository.name == "AIExpenseTracker"
            assert (
                repository.full_name
                == "Hitesh-1501/AIExpenseTracker"
            )
            assert repository.owner == "Hitesh-1501"
            assert repository.visibility == "public"
            assert repository.default_branch == "master"
            assert repository.language == "Kotlin"
            assert repository.github_updated_at is not None
            assert repository.github_updated_at.isoformat() == (
                "2026-10-13T08:30:00+00:00"
            )

            # Cleanup
            await db.delete(repository)
            await db.delete(github_account)
            await db.delete(user)

            await db.commit()

        except Exception:
            await db.rollback()
            raise

@pytest.mark.asyncio
async def test_repository_sync_updates_existing_repository():
    async with AsyncSessionLocal() as db:
        try:
            # Create user
            user = User(
                email=f"sync-update-{uuid4()}@example.com",
                username=f"sync_update_{uuid4().hex[:8]}",
            )

            db.add(user)
            await db.flush()

            # Create GitHub account
            github_account = GitHubAccount(
                user_id=user.id,
                github_id=uuid4().int % 2_000_000_000,
                github_username=f"github_update_{uuid4().hex[:8]}",
                access_token=f"sync-token-{uuid4()}",
                avatar_url="https://github.com/test.png",
            )

            db.add(github_account)
            await db.flush()

            # Initial GitHub repository data
            github_repository = {
                "id": 987654321,
                "name": "SyncTestRepository",
                "full_name": "test-user/SyncTestRepository",
                "description": "Initial description",
                "private": False,
                "owner": {
                    "login": "test-user",
                },
                "default_branch": "main",
                "html_url": (
                    "https://github.com/"
                    "test-user/SyncTestRepository"
                ),
                "language": "Kotlin",
                "updated_at": "2026-10-12T08:30:00Z",
            }

            service = RepositorySyncService(db)

            # First synchronization → CREATE
            repository = await service.sync_repository(
                github_account_id=github_account.id,
                github_repository=github_repository,
            )

            original_repository_id = repository.id

            assert original_repository_id is not None
            assert repository.github_id == 987654321
            assert repository.name == "SyncTestRepository"
            assert repository.description == "Initial description"
            assert repository.default_branch == "main"

            # Change GitHub repository data
            updated_github_repository = {
                **github_repository,
                "name": "SyncTestRepositoryUpdated",
                "description": "Updated description",
                "default_branch": "develop",
                "private": True,
                "language": "Java",
                "updated_at": "2026-10-13T09:45:00Z",
            }

            # Second synchronization → UPDATE
            updated_repository = await service.sync_repository(
                github_account_id=github_account.id,
                github_repository=updated_github_repository,
            )

            # Same database repository
            assert updated_repository.id == original_repository_id

            # GitHub ID remains the same
            assert updated_repository.github_id == 987654321

            # Updated fields
            assert (
                updated_repository.name
                == "SyncTestRepositoryUpdated"
            )
            assert (
                updated_repository.description
                == "Updated description"
            )
            assert updated_repository.default_branch == "develop"
            assert updated_repository.visibility == "private"
            assert updated_repository.language == "Java"
            assert updated_repository.github_updated_at is not None
            assert updated_repository.github_updated_at.isoformat() == (
                "2026-10-13T09:45:00+00:00"
            )

            # Cleanup
            await db.delete(updated_repository)
            await db.delete(github_account)
            await db.delete(user)

            await db.commit()

        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_repository_sync_clears_optional_metadata_removed_by_github():
    async with AsyncSessionLocal() as db:
        user = User(
            email=f"sync-clear-{uuid4()}@example.com",
            username=f"sync_clear_{uuid4().hex[:8]}",
        )
        db.add(user)
        await db.flush()
        github_account = GitHubAccount(
            user_id=user.id,
            github_id=uuid4().int % 2_000_000_000,
            github_username=f"github_clear_{uuid4().hex[:8]}",
            access_token=f"sync-token-{uuid4()}",
            avatar_url="https://github.com/test.png",
        )
        db.add(github_account)
        await db.flush()

        github_repository = {
            "id": uuid4().int % 2_000_000_000,
            "name": "metadata-test",
            "full_name": "test-user/metadata-test",
            "description": "Description that GitHub later removes",
            "private": False,
            "owner": {"login": "test-user"},
            "default_branch": "main",
            "html_url": "https://github.com/test-user/metadata-test",
            "language": "Python",
            "updated_at": "2026-10-13T09:45:00Z",
        }
        service = RepositorySyncService(db)
        repository = await service.sync_repository(
            github_account_id=github_account.id,
            github_repository=github_repository,
        )
        assert repository.description is not None
        assert repository.language == "Python"

        refreshed = await service.sync_repository(
            github_account_id=github_account.id,
            github_repository={
                **github_repository,
                "description": None,
                "language": None,
            },
        )

        assert refreshed.id == repository.id
        assert refreshed.description is None
        assert refreshed.language is None
        await db.rollback()
