from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone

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
from app.security.github_token_cipher import GitHubTokenEncryptionError
from app.repositories.repository_repository import RepositoryRepository
from github.repositories.fetcher import RepositoryFetcher
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubError,
    GitHubPermissionError,
    GitHubRateLimitError,
)

from app.schemas.github_configuration import (
    ConfigurationSaveRequest,
    ConfigurationValidationRequest,
    ConfigurationValidationResponse,
    GitHubConfigurationResponse,
    GitHubRepositoryPermissionsResponse,
)
from app.schemas.repository import (
    RepositoryListResponse,
    RepositoryPaginationMeta,
    RepositoryResponse,
    RepositorySyncSummaryResponse,
)
from app.services.project_configuration_validation_service import (
    ProjectConfigurationValidationService,
)
from app.services.project_configuration_service import (
    ProjectConfigurationService,
)
from app.services.repository_sync_service import (
    RepositorySyncService,
)

router = APIRouter(
    prefix="/github",
    tags=["GitHub"],
)

# Safety cap on how many pages a single sync run will fetch, so an
# account with an unexpectedly huge number of repositories can't turn
# one request into thousands of GitHub API calls.
MAX_SYNC_PAGES = 20
SYNC_PAGE_SIZE = 100


def _require_repository_available(repository) -> None:
    if repository.availability_status != "available":
        raise AppException(
            message=(
                "This repository is no longer available to the connected "
                "GitHub account. Reauthorize access and complete a repository "
                "sync before starting a new action."
            ),
            status_code=409,
            code="REPOSITORY_ACCESS_UNAVAILABLE",
        )


def _sync_error_category(error: GitHubError) -> str:
    if isinstance(error, GitHubAuthenticationError):
        return "authentication"
    if isinstance(error, GitHubPermissionError):
        return "permission"
    if isinstance(error, GitHubRateLimitError):
        return "rate_limit"
    if isinstance(error, GitHubConnectionError):
        return "connection"
    return "provider"


def _credential_error_category(error: GitHubTokenEncryptionError) -> str:
    return {
        "GITHUB_CREDENTIAL_MIGRATION_REQUIRED": "credential_migration",
        "GITHUB_REAUTHORIZATION_REQUIRED": "reauthorization",
        "GITHUB_TOKEN_KEY_UNAVAILABLE": "encryption_key",
        "GITHUB_TOKEN_DECRYPTION_FAILED": "credential_decryption",
        "GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED": "encryption_configuration",
    }.get(error.code, "credential_encryption")


@router.post(
    "/repositories/sync",
    response_model=RepositorySyncSummaryResponse,
    summary="Synchronize the authenticated account's repositories from GitHub",
)
async def sync_github_repositories(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    start_page: int = Query(default=1, ge=1),
) -> RepositorySyncSummaryResponse:
    """Pull repositories from GitHub and upsert them into DevPilot.

    This is the write path: it walks every page of the authenticated
    account's repositories on GitHub, up to a safety cap of
    ``MAX_SYNC_PAGES`` pages, and stores/updates each one locally. The
    list endpoint below reads from this local copy rather than calling
    GitHub on every request.
    """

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

    try:
        github_client = GitHubAccountClientService.create_client(
            github_account
        )
    except GitHubTokenEncryptionError as error:
        github_account.last_sync_completed_at = datetime.now(timezone.utc)
        github_account.last_sync_status = "failed"
        github_account.last_sync_error_category = _credential_error_category(error)
        if error.code in {
            "GITHUB_CREDENTIAL_MIGRATION_REQUIRED",
            "GITHUB_REAUTHORIZATION_REQUIRED",
            "GITHUB_TOKEN_KEY_UNAVAILABLE",
            "GITHUB_TOKEN_DECRYPTION_FAILED",
        }:
            github_account.connection_status = "reconnect_required"
        await db.commit()
        raise

    pages_fetched = 0
    try:
        fetcher = RepositoryFetcher(github_client)
        repository_sync_service = RepositorySyncService(db)

        synced_count = 0
        page = start_page
        seen_github_ids: set[int] = set()
        has_next = False

        while pages_fetched < MAX_SYNC_PAGES:
            result = await fetcher.list_user_repositories(
                page=page,
                per_page=SYNC_PAGE_SIZE,
            )

            pages_fetched += 1

            for github_repository in result.repositories:
                seen_github_ids.add(int(github_repository["id"]))
                await repository_sync_service.sync_repository(
                    github_account_id=github_account.id,
                    github_repository=github_repository,
                )
                synced_count += 1

            has_next = result.pagination.has_next
            if not has_next:
                break

            page += 1

        completed_at = datetime.now(timezone.utc)
        authoritative_complete = start_page == 1 and not has_next
        unavailable_count = 0
        if authoritative_complete:
            unavailable_count = await repository_sync_service.reconcile_complete_sync(
                github_account.id, seen_github_ids
            )
        github_account.last_sync_completed_at = completed_at
        github_account.last_sync_status = "complete" if authoritative_complete else "partial"
        github_account.last_sync_error_category = None
        github_account.last_access_verified_at = completed_at
        await db.commit()

        return RepositorySyncSummaryResponse(
            synced_count=synced_count,
            pages_fetched=pages_fetched,
            status=github_account.last_sync_status,
            complete=authoritative_complete,
            next_page=page + 1 if has_next else None,
            unavailable_count=unavailable_count,
            completed_at=completed_at,
        )
    except GitHubError as error:
        # GitHub failures do not invalidate already persisted repository rows.
        # Persist only a bounded category; never store provider bodies or tokens.
        github_account.last_sync_completed_at = datetime.now(timezone.utc)
        github_account.last_sync_status = "partial" if pages_fetched else "failed"
        github_account.last_sync_error_category = _sync_error_category(error)
        if isinstance(error, GitHubAuthenticationError):
            github_account.connection_status = "reconnect_required"
        elif isinstance(error, GitHubPermissionError):
            # A permission response can reflect scope or organization policy;
            # do not claim either one without stronger provider evidence.
            github_account.connection_status = "authorization_attention"
        await db.commit()
        raise
    finally:
        await github_client.close()


@router.get(
    "/repositories",
    response_model=RepositoryListResponse,
    summary="List repositories synced for the authenticated GitHub account",
)
async def list_github_repositories(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    search: str | None = Query(default=None, min_length=1),
    visibility: str | None = Query(default=None, pattern="^(public|private)$"),
    language: str | None = Query(default=None, min_length=1, max_length=100),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=100, ge=1, le=100),
) -> RepositoryListResponse:
    """Return repositories already synced into DevPilot for this account.

    Reads from DevPilot's own database, not GitHub — call the sync
    endpoint first (or wait for the periodic sync) to bring in new or
    updated repositories.
    """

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

    repository_repository = RepositoryRepository(db)

    repositories, total_count = (
        await repository_repository.list_by_github_account(
            github_account.id,
            search=search,
            visibility=visibility,
            language=language,
            page=page,
            per_page=per_page,
        )
    )

    total_pages = math.ceil(total_count / per_page) if total_count else 0

    return RepositoryListResponse(
        repositories=[
            RepositoryResponse.model_validate(repository)
            for repository in repositories
        ],
        pagination=RepositoryPaginationMeta(
            page=page,
            per_page=per_page,
            total_count=total_count,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        ),
    )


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

    _require_repository_available(repository)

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
    "/repositories/{repository_id}",
    response_model=RepositoryResponse,
    summary="Get an owned DevPilot repository",
)
async def get_github_repository(
    repository_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> RepositoryResponse:
    """Return one locally synced repository owned by the caller."""

    repository = await RepositoryRepository(db).get_by_id(repository_id)

    if repository is None:
        raise AppException(
            message="Repository not found.",
            status_code=404,
            code="REPOSITORY_NOT_FOUND",
        )

    github_account = await GitHubAccountRepository(db).get_by_user_id(
        current_user.id
    )

    if (
        github_account is None
        or repository.github_account_id != github_account.id
    ):
        raise AppException(
            message="You do not have access to this repository.",
            status_code=403,
            code="REPOSITORY_ACCESS_DENIED",
        )

    return RepositoryResponse.model_validate(repository)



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

    _require_repository_available(repository)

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
        workflow_notifications_enabled=(
            configuration.workflow_notifications_enabled
        ),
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

    repository = await RepositoryRepository(db).get_by_id(repository_id)
    github_account = await GitHubAccountRepository(db).get_by_user_id(current_user.id)
    if repository is None:
        raise AppException(message="Repository not found.", status_code=404, code="REPOSITORY_NOT_FOUND")
    if github_account is None or repository.github_account_id != github_account.id:
        raise AppException(message="You do not have access to this repository.", status_code=403, code="REPOSITORY_ACCESS_DENIED")
    _require_repository_available(repository)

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

    validation_service = ProjectConfigurationValidationService(db)
    validation = await validation_service.validate(
        request=ConfigurationValidationRequest(
            repository_id=request.repository_id,
            configured_branch=request.configured_branch,
            draft_pull_requests_enabled=(
                request.draft_pull_requests_enabled
            ),
        ),
        user_id=current_user.id,
    )

    if not validation.valid:
        raise AppException(
            message=" ".join(validation.errors),
            status_code=422,
            code="CONFIGURATION_VALIDATION_FAILED",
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

    _require_repository_available(repository)

    configuration_service = ProjectConfigurationService(db)

    configuration = await configuration_service.save_or_update_configuration(
        repository_id=request.repository_id,
        configured_branch=request.configured_branch,
        ai_analysis_enabled=request.ai_analysis_enabled,
        automatic_issue_analysis_enabled=(
            request.automatic_issue_analysis_enabled
        ),
        draft_pull_requests_enabled=request.draft_pull_requests_enabled,
        workflow_notifications_enabled=(
            request.workflow_notifications_enabled
        ),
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
        workflow_notifications_enabled=(
            configuration.workflow_notifications_enabled
        ),
    )
