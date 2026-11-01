from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.repositories.github_account_repository import GitHubAccountRepository
from app.repositories.repository_repository import RepositoryRepository


class PrivateRepositoryAccessService:
    """Account-first authorization boundary for repository operations.

    Ownership is established before callers are allowed to construct a GitHub
    client. Live GitHub requests remain the current-access proof for operations
    that fetch fresh private data.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def require_owned_repository(
        self, user: User, repository_id: uuid.UUID, *, require_current_access: bool = False
    ) -> tuple[Repository, GitHubAccount]:
        account = await GitHubAccountRepository(self.db).get_by_user_id(user.id)
        if account is None:
            raise AppException("GitHub account is not connected.", 404, "GITHUB_ACCOUNT_NOT_CONNECTED")

        repository = await RepositoryRepository(self.db).get_by_id(repository_id)
        if repository is None or repository.github_account_id != account.id:
            # Deliberately do not confirm whether a foreign/private repository exists.
            raise AppException("You do not have access to this repository.", 403, "REPOSITORY_ACCESS_DENIED")

        if require_current_access and repository.visibility.lower() == "private":
            scopes = {scope.lower() for scope in (account.granted_scopes or [])}
            if "repo" not in scopes or account.connection_status != "private_authorized":
                raise AppException(
                    "Private repository access requires GitHub reauthorization.",
                    403,
                    "PRIVATE_REPOSITORY_SCOPE_REQUIRED",
                )

        if require_current_access and repository.availability_status != "available":
            raise AppException(
                "Current GitHub access is unavailable. Reauthorize and synchronize before starting new work.",
                409,
                "GITHUB_REPOSITORY_UNAVAILABLE",
            )
        return repository, account
