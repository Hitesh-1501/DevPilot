import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.project_configuration import ProjectConfiguration
from app.models.repository import Repository
from app.models.user import User
from app.repositories.project_configuration_repository import (
    ProjectConfigurationRepository,
)


@pytest.mark.asyncio
async def test_project_configuration_repository_operations():
    async with AsyncSessionLocal() as db:
        try:
            # Create user
            user = User(
                email=f"config-test-{uuid4()}@example.com",
                username=f"config_test_{uuid4().hex[:8]}",
            )

            db.add(user)
            await db.flush()

            # Create GitHub account
            github_account = GitHubAccount(
                user_id=user.id,
                github_id=uuid4().int % 2_000_000_000,
                github_username=f"github_config_{uuid4().hex[:8]}",
                access_token=f"test-token-{uuid4()}",
                avatar_url="https://github.com/test.png",
            )

            db.add(github_account)
            await db.flush()

            # Create repository
            repository = Repository(
                github_account_id=github_account.id,
                github_id=uuid4().int % 2_000_000_000,
                name=f"test-repo-{uuid4().hex[:8]}",
                full_name=f"test-user/test-repo-{uuid4().hex[:8]}",
                owner="test-user",
                visibility="private",
                default_branch="main",
                html_url="https://github.com/test-user/test-repo",
            )

            db.add(repository)
            await db.flush()

            configuration_repository = (
                ProjectConfigurationRepository(db)
            )

            # Create configuration
            configuration = ProjectConfiguration(
                repository_id=repository.id,
                configured_branch="main",
                ai_analysis_enabled=True,
                automatic_issue_analysis_enabled=True,
                draft_pull_requests_enabled=False,
            )

            created_configuration = (
                await configuration_repository.create(
                    configuration
                )
            )

            assert created_configuration.id is not None
            assert created_configuration.repository_id == repository.id
            assert created_configuration.configured_branch == "main"
            assert created_configuration.ai_analysis_enabled is True
            assert (
                created_configuration.automatic_issue_analysis_enabled
                is True
            )
            assert (
                created_configuration.draft_pull_requests_enabled
                is False
            )

            # Get by ID
            found_by_id = (
                await configuration_repository.get_by_id(
                    created_configuration.id
                )
            )

            assert found_by_id is not None
            assert found_by_id.id == created_configuration.id

            # Get by repository ID
            found_by_repository = (
                await configuration_repository.get_by_repository_id(
                    repository.id
                )
            )

            assert found_by_repository is not None
            assert found_by_repository.id == created_configuration.id

            # Update configuration
            created_configuration.configured_branch = "develop"
            created_configuration.ai_analysis_enabled = False
            created_configuration.draft_pull_requests_enabled = True

            updated_configuration = (
                await configuration_repository.update(
                    created_configuration
                )
            )

            assert updated_configuration.configured_branch == "develop"
            assert updated_configuration.ai_analysis_enabled is False
            assert (
                updated_configuration.draft_pull_requests_enabled
                is True
            )

            # Delete configuration
            await configuration_repository.delete(
                updated_configuration
            )

            # Cleanup
            await db.delete(repository)
            await db.delete(github_account)
            await db.delete(user)

            await db.commit()

        except Exception:
            await db.rollback()
            raise