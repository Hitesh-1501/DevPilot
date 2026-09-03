from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.repository_repository import RepositoryRepository
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)
from app.repositories.github_account_repository import GitHubAccountRepository
from github.repositories.fetcher import RepositoryFetcher
from app.schemas.github_configuration import (
    ConfigurationValidationRequest,
    ConfigurationValidationResponse,
)


class ProjectConfigurationValidationService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository_repository = RepositoryRepository(db)
        self.github_account_repository = GitHubAccountRepository(db)

    async def validate(
        self,
        request: ConfigurationValidationRequest,
        user_id,
    ) -> ConfigurationValidationResponse:

        errors: list[str] = []

        repository = await self.repository_repository.get_by_id(
            request.repository_id
        )

        if repository is None:
            return ConfigurationValidationResponse(
                valid=False,
                repository_id=request.repository_id,
                configured_branch=request.configured_branch,
                permissions={
                    "read_repository_code": False,
                    "read_issues": False,
                    "read_pull_requests": False,
                    "read_branches": False,
                    "create_draft_pull_requests": False,
                },
                errors=["Repository not found."],
            )

        github_account = await self.github_account_repository.get_by_user_id(
            user_id
        )

        if github_account is None:
            return ConfigurationValidationResponse(
                valid=False,
                repository_id=request.repository_id,
                configured_branch=request.configured_branch,
                permissions={
                    "read_repository_code": False,
                    "read_issues": False,
                    "read_pull_requests": False,
                    "read_branches": False,
                    "create_draft_pull_requests": False,
                },
                errors=["GitHub account is not connected."],
            )

        if repository.github_account_id != github_account.id:
            return ConfigurationValidationResponse(
                valid=False,
                repository_id=request.repository_id,
                configured_branch=request.configured_branch,
                permissions={
                    "read_repository_code": False,
                    "read_issues": False,
                    "read_pull_requests": False,
                    "read_branches": False,
                    "create_draft_pull_requests": False,
                },
                errors=[
                    "Repository does not belong to your GitHub account."
                ],
            )

        github_client = GitHubAccountClientService.create_client(
            github_account
        )

        try:
            fetcher = RepositoryFetcher(github_client)

            branches_result = await fetcher.list_branches(
                repository.owner,
                repository.name,
                page=1,
                per_page=100,
            )

            branch_names = {
                branch["name"]
                for branch in branches_result.branches
            }

            if request.configured_branch not in branch_names:
                errors.append(
                    "Configured branch does not exist."
                )

            github_permissions = (
                await fetcher.get_repository_permissions(
                    repository.owner,
                    repository.name,
                )
            )

            permissions = {
                "read_repository_code": github_permissions.pull,
                "read_issues": github_permissions.pull,
                "read_pull_requests": github_permissions.pull,
                "read_branches": github_permissions.pull,
                "create_draft_pull_requests": github_permissions.push,
            }

            if not permissions["read_repository_code"]:
                errors.append(
                    "Read repository code permission is required."
                )

            if not permissions["read_issues"]:
                errors.append(
                    "Read issues permission is required."
                )

            if not permissions["read_pull_requests"]:
                errors.append(
                    "Read pull requests permission is required."
                )

            if not permissions["read_branches"]:
                errors.append(
                    "Read branches permission is required."
                )

            if not permissions["create_draft_pull_requests"]:
                errors.append(
                    "Create draft pull requests permission is required."
                )

            return ConfigurationValidationResponse(
                valid=not errors,
                repository_id=repository.id,
                configured_branch=request.configured_branch,
                permissions=permissions,
                errors=errors,
            )

        finally:
            await github_client.close()