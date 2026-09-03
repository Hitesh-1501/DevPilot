from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import CurrentUser, get_db
from app.core.exceptions import AppException
from app.repositories.github_account_repository import (
    GitHubAccountRepository,
)
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)
from app.repositories.repository_repository import RepositoryRepository
from github.repositories.fetcher import RepositoryFetcher

from app.schemas.github_configuration import (
    ConfigurationSaveRequest,
    ConfigurationValidationRequest,
    ConfigurationValidationResponse,
    GitHubConfigurationResponse,
    GitHubRepositoryPermissionsResponse,
)
from app.services.project_configuration_validation_service import (
    ProjectConfigurationValidationService,
)
from app.services.project_configuration_service import (
    ProjectConfigurationService,
)
import uuid
from app.services.repository_sync_service import (
    RepositorySyncService,
)

router = APIRouter(
    prefix="/github",
    tags=["GitHub"],
)


@router.get(
    "/repositories",
    summary="List repositories accessible to the authenticated GitHub account",
)
async def list_github_repositories(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
):
    """Return repositories accessible to the current user's GitHub account."""

    github_account_repository = GitHubAccountRepository(db)

    github_account = await github_account_repository.get_by_user_id(
        current_user.id
    )

    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        fetcher = RepositoryFetcher(github_client)

        result = await fetcher.list_user_repositories(
            page=page,
            per_page=per_page,
        )

        repository_sync_service = RepositorySyncService(db)

        synced_repositories = []

        for github_repository in result.repositories:
            repository = await repository_sync_service.sync_repository(
                github_account_id=github_account.id,
                github_repository=github_repository,
            )

            synced_repositories.append(repository)

        return {
            "repositories": [
                {
                    "id": str(repository.id),
                    "github_id": repository.github_id,
                    "name": repository.name,
                    "full_name": repository.full_name,
                    "description": repository.description,
                    "owner": repository.owner,
                    "visibility": repository.visibility,
                    "default_branch": repository.default_branch,
                    "html_url": repository.html_url,
                    "language": repository.language,
                }
                for repository in synced_repositories
            ],  
            "pagination": {
                "has_next": result.pagination.has_next,
                "has_previous": result.pagination.has_previous,
                "next": result.pagination.next,
                "previous": result.pagination.prev,
                "first": result.pagination.first,
                "last": result.pagination.last,
            },
         }
    finally:
        await github_client.close()


@router.get(
    "/repositories/{repository_id}/branches",
    summary="List branches for a DevPilot repository",
)
async def list_repository_branches(
    repository_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
):
    """Return branches for a selected DevPilot repository."""

    repository_repository = RepositoryRepository(db)

    repository = await repository_repository.get_by_id(
        repository_id
    )

    if repository is None:
        raise AppException(
            message="Repository not found.",
            status_code=404,
            code="REPOSITORY_NOT_FOUND",
        )

  
    github_account_repository = GitHubAccountRepository(db)

    github_account = await github_account_repository.get_by_user_id(
        current_user.id
    )

    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    if repository.github_account_id != github_account.id:
        raise AppException(
            message="Repository does not belong to your GitHub account.",
            status_code=403,
            code="REPOSITORY_ACCESS_DENIED",
        )

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        fetcher = RepositoryFetcher(github_client)

        result = await fetcher.list_branches(
            repository.owner,
            repository.name,
            page=page,
            per_page=per_page,
        )

        return {
            "repository_id": str(repository.id),
            "branches": result.branches,
            "pagination": {
                "has_next": result.pagination.has_next,
                "has_previous": result.pagination.has_previous,
                "next": result.pagination.next,
                "previous": result.pagination.prev,
                "first": result.pagination.first,
                "last": result.pagination.last,
            },
        }

    finally:
        await github_client.close()



@router.get(
    "/repositories/{repository_id}/permissions",
    response_model=GitHubRepositoryPermissionsResponse,
    summary="Get permissions for a DevPilot repository",
)
async def get_repository_permissions(
    repository_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> GitHubRepositoryPermissionsResponse:
    """Return GitHub permissions for a selected DevPilot repository."""

    repository_repository = RepositoryRepository(db)

    repository = await repository_repository.get_by_id(
        repository_id
    )

    if repository is None:
        raise AppException(
            message="Repository not found.",
            status_code=404,
            code="REPOSITORY_NOT_FOUND",
        )

    github_account_repository = GitHubAccountRepository(db)

    github_account = await github_account_repository.get_by_user_id(
        current_user.id
    )

    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    if repository.github_account_id != github_account.id:
        raise AppException(
            message="Repository does not belong to your GitHub account.",
            status_code=403,
            code="REPOSITORY_ACCESS_DENIED",
        )

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        fetcher = RepositoryFetcher(github_client)

        permissions = await fetcher.get_repository_permissions(
            repository.owner,
            repository.name,
        )

        return GitHubRepositoryPermissionsResponse(
            repository_id=repository.id,
            permissions={
                "read_repository_code": permissions.pull,
                "read_issues": permissions.pull,
                "read_pull_requests": permissions.pull,
                "read_branches": permissions.pull,
                "create_draft_pull_requests": permissions.push,
            },
        )
    finally:
        await github_client.close()


@router.get(
    "/repositories/{repository_id}/configuration",
    response_model=GitHubConfigurationResponse,
    summary="Get repository configuration",
)
async def get_repository_configuration(
    repository_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> GitHubConfigurationResponse:
    """Return the saved configuration for a repository."""

    repository_repository = RepositoryRepository(db)
    repository = await repository_repository.get_by_id(repository_id)

    if repository is None:
        raise AppException(
            message="Repository not found.",
            status_code=404,
            code="REPOSITORY_NOT_FOUND",
        )

    github_account_repository = GitHubAccountRepository(db)
    github_account = await github_account_repository.get_by_user_id(
        current_user.id
    )

    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    if repository.github_account_id != github_account.id:
        raise AppException(
            message="You do not have access to this repository.",
            status_code=403,
            code="REPOSITORY_ACCESS_DENIED",
        )

    configuration_service = ProjectConfigurationService(db)
    configuration = await configuration_service.get_by_repository_id(
        repository_id
    )

    if configuration is None:
        raise AppException(
            message="Repository configuration not found.",
            status_code=404,
            code="CONFIGURATION_NOT_FOUND",
        )

    return GitHubConfigurationResponse(
        repository_owner=repository.owner,
        repository_name=repository.name,
        configured_branch=configuration.configured_branch,
        ai_analysis_enabled=configuration.ai_analysis_enabled,
        automatic_issue_analysis_enabled=(
            configuration.automatic_issue_analysis_enabled
        ),
        draft_pull_requests_enabled=configuration.draft_pull_requests_enabled,
    )


@router.post(
    "/repositories/{repository_id}/configuration/validate",
    response_model=ConfigurationValidationResponse,
    summary="Validate repository configuration",
)
async def validate_repository_configuration(
    repository_id: uuid.UUID,
    request: ConfigurationValidationRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ConfigurationValidationResponse:
    """Validate configuration for the selected repository."""

    if request.repository_id != repository_id:
        raise AppException(
            message="Repository ID in request body does not match path.",
            status_code=400,
            code="REPOSITORY_ID_MISMATCH",
        )

    validation_service = ProjectConfigurationValidationService(db)

    return await validation_service.validate(
        request=request,
        user_id=current_user.id,
    )
        
@router.post(
    "/repositories/{repository_id}/configuration",
    response_model=GitHubConfigurationResponse,
    summary="Save or update repository configuration",
)
async def save_repository_configuration(
    repository_id: uuid.UUID,
    request: ConfigurationSaveRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> GitHubConfigurationResponse:
    """Save or update configuration for the selected repository."""

    if request.repository_id != repository_id:
        raise AppException(
            message="Repository ID in request body does not match path.",
            status_code=400,
            code="REPOSITORY_ID_MISMATCH",
        )

    repository_repository = RepositoryRepository(db)

    repository = await repository_repository.get_by_id(
        repository_id
    )

    if repository is None:
        raise AppException(
            message="Repository not found.",
            status_code=404,
            code="REPOSITORY_NOT_FOUND",
        )

    github_account_repository = GitHubAccountRepository(db)

    github_account = await github_account_repository.get_by_user_id(
        current_user.id
    )

    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    if repository.github_account_id != github_account.id:
        raise AppException(
            message="You do not have access to this repository.",
            status_code=403,
            code="REPOSITORY_ACCESS_DENIED",
        )

    configuration_service = ProjectConfigurationService(db)

    configuration = await configuration_service.save_or_update_configuration(
        repository_id=request.repository_id,
        configured_branch=request.configured_branch,
        ai_analysis_enabled=request.ai_analysis_enabled,
        automatic_issue_analysis_enabled=(
            request.automatic_issue_analysis_enabled
        ),
        draft_pull_requests_enabled=request.draft_pull_requests_enabled,
    )

    return GitHubConfigurationResponse(
        repository_owner=repository.owner,
        repository_name=repository.name,
        configured_branch=configuration.configured_branch,
        ai_analysis_enabled=configuration.ai_analysis_enabled,
        automatic_issue_analysis_enabled=(
            configuration.automatic_issue_analysis_enabled
        ),
        draft_pull_requests_enabled=(
            configuration.draft_pull_requests_enabled
        ),
    )
