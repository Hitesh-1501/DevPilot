import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.services.project_configuration_service import (
    ProjectConfigurationService,
)


@pytest.mark.asyncio
async def test_project_configuration_service_operations():
    async with AsyncSessionLocal() as db:
        try:
            # Create user
            user = User(
                email=f"service-test-{uuid4()}@example.com",
                username=f"service_test_{uuid4().hex[:8]}",
            )

            db.add(user)
            await db.flush()

            # Create GitHub account
            github_account = GitHubAccount(
                user_id=user.id,
                github_id=uuid4().int % 2_000_000_000,
                github_username=f"github_service_{uuid4().hex[:8]}",
                access_token=f"service-token-{uuid4()}",
                avatar_url="https://github.com/test.png",
            )

            db.add(github_account)
            await db.flush()

            # Create repository
            repository = Repository(
                github_account_id=github_account.id,
                github_id=uuid4().int % 2_000_000_000,
                name=f"service-repo-{uuid4().hex[:8]}",
                full_name=f"test-user/service-repo-{uuid4().hex[:8]}",
                owner="test-user",
                visibility="private",
                default_branch="main",
                html_url="https://github.com/test-user/service-repo",
            )

            db.add(repository)
            await db.flush()

            service = ProjectConfigurationService(db)

            # Create configuration
            configuration = await service.create_configuration(
                repository_id=repository.id,
                configured_branch="main",
                ai_analysis_enabled=True,
                automatic_issue_analysis_enabled=True,
                draft_pull_requests_enabled=False,
                workflow_notifications_enabled=False,
            )

            assert configuration.id is not None
            assert configuration.repository_id == repository.id
            assert configuration.configured_branch == "main"
            assert configuration.ai_analysis_enabled is True
            assert (
                configuration.automatic_issue_analysis_enabled
                is True
            )
            assert configuration.draft_pull_requests_enabled is False
            assert configuration.workflow_notifications_enabled is False

            # Get configuration
            found_configuration = (
                await service.get_by_repository_id(
                    repository.id
                )
            )

            assert found_configuration is not None
            assert found_configuration.id == configuration.id

            # Update configuration
            updated_configuration = (
                await service.update_configuration(
                    configuration=configuration,
                    configured_branch="develop",
                    ai_analysis_enabled=False,
                    automatic_issue_analysis_enabled=False,
                    draft_pull_requests_enabled=True,
                    workflow_notifications_enabled=True,
                )
            )

            assert (
                updated_configuration.configured_branch
                == "develop"
            )
            assert updated_configuration.ai_analysis_enabled is False
            assert (
                updated_configuration.automatic_issue_analysis_enabled
                is False
            )
            assert (
                updated_configuration.draft_pull_requests_enabled
                is True
            )
            assert updated_configuration.workflow_notifications_enabled is True

            # Cleanup
            await db.delete(updated_configuration)
            await db.delete(repository)
            await db.delete(github_account)
            await db.delete(user)

            await db.commit()

        except Exception:
            await db.rollback()
            raise
