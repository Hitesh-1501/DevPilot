from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.repository import Repository
from app.services.project_configuration_service import ProjectConfigurationService
from github.branches import BranchManager
from github.utils.client import GitHubClient
from github.utils.exceptions import GitHubError


@dataclass(frozen=True)
class SourceIdentity:
    branch: str
    revision: str
    configured: bool


class SourceIdentityError(Exception):
    """A repository source branch cannot be pinned without guessing."""


class SourceIdentityService:
    """Resolve the one repository branch used by a new execution snapshot."""

    def __init__(self, db: AsyncSession) -> None:
        self.configurations = ProjectConfigurationService(db)

    async def resolve(self, repository: Repository, client: GitHubClient) -> SourceIdentity:
        configuration = await self.configurations.get_by_repository_id(repository.id)
        configured_branch = (
            configuration.configured_branch.strip()
            if configuration is not None and configuration.configured_branch
            else ""
        )
        configured = bool(configured_branch)
        branch = configured_branch or (repository.default_branch or "").strip()
        if not branch:
            raise SourceIdentityError("The repository has no configured or default source branch.")

        try:
            revision = await BranchManager(client).get_ref_sha(
                repository.owner, repository.name, branch
            )
        except GitHubError as error:
            if configured:
                raise SourceIdentityError(
                    f"Configured branch '{branch}' is missing or inaccessible. Validate repository configuration before continuing."
                ) from error
            raise SourceIdentityError(
                f"Default branch '{branch}' is missing or inaccessible. Configure a valid source branch before continuing."
            ) from error

        if len(revision) != 40:
            raise SourceIdentityError("GitHub did not return a complete source revision.")
        return SourceIdentity(branch=branch, revision=revision, configured=configured)
