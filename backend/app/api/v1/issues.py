from __future__ import annotations

import logging
import math
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ai.context.issue_context import IssueComment
from app.api.dependencies import CurrentUser, get_db
from app.core.exceptions import AppException
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.repositories.github_account_repository import (
    GitHubAccountRepository,
)
from app.repositories.repository_repository import RepositoryRepository
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)
from app.services.issue_analysis_service import IssueAnalysisService
from app.services.issue_service import IssueService
from app.services.issue_sync_service import IssueSyncService
from app.schemas.issue import (
    GitHubPaginationMeta,
    IssueCommentListResponse,
    IssueCommentResponse,
    IssueListResponse,
    IssuePaginationMeta,
    IssueResponse,
    IssueSyncSummaryResponse,
)
from app.schemas.issue_analysis import (
    IssueAnalysisListResponse,
    IssueAnalysisResponse,
)
from github.issues.fetcher import IssueFetcher

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/github",
    tags=["Issues"],
)

# Safety cap on how many pages a single sync run will fetch, so a
# runaway or unexpectedly huge repository can't turn one request into
# thousands of GitHub API calls.
MAX_SYNC_PAGES = 20
SYNC_PAGE_SIZE = 100


async def _get_owned_repository(
    db: AsyncSession,
    current_user: User,
    repository_id: uuid.UUID,
) -> tuple[Repository, GitHubAccount]:
    """Look up a repository and confirm it belongs to the current user.

    Shared by every issue endpoint below, mirroring the ownership check
    already used across the repository/branch/configuration endpoints.
    Returns both the repository and the caller's GitHub account, since
    every endpoint that needs one ends up needing the other too.
    """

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

    return repository, github_account


@router.post(
    "/repositories/{repository_id}/issues/sync",
    response_model=IssueSyncSummaryResponse,
    summary="Synchronize a repository's issues from GitHub",
)
async def sync_repository_issues(
    repository_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> IssueSyncSummaryResponse:
    """Pull issues from GitHub and upsert them into DevPilot.

    This is the write path: it walks every page of the repository's
    issues on GitHub (open and closed, pull requests excluded) and
    stores/updates each one locally, up to a safety cap of
    ``MAX_SYNC_PAGES`` pages. The list/get endpoints below read from
    this local copy rather than calling GitHub on every request.
    """

    repository, github_account = await _get_owned_repository(
        db, current_user, repository_id
    )

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        fetcher = IssueFetcher(github_client)
        sync_service = IssueSyncService(db)

        synced_count = 0
        pages_fetched = 0
        page = 1

        while pages_fetched < MAX_SYNC_PAGES:
            result = await fetcher.list_repository_issues(
                repository.owner,
                repository.name,
                state="all",
                page=page,
                per_page=SYNC_PAGE_SIZE,
            )

            pages_fetched += 1

            if result.issues:
                synced = await sync_service.sync_issues(
                    repository.id,
                    result.issues,
                )
                synced_count += len(synced)

            if not result.pagination.has_next:
                break

            page += 1

        await db.commit()

        return IssueSyncSummaryResponse(
            repository_id=repository.id,
            synced_count=synced_count,
            pages_fetched=pages_fetched,
        )
    finally:
        await github_client.close()


@router.get(
    "/repositories/{repository_id}/issues",
    response_model=IssueListResponse,
    summary="List a repository's synced issues",
)
async def list_repository_issues(
    repository_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    state: Literal["open", "closed", "all"] = "open",
    search: str | None = Query(default=None, min_length=1),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
) -> IssueListResponse:
    """Return issues already synced into DevPilot for this repository.

    Reads from DevPilot's own database, not GitHub — call the sync
    endpoint first (or wait for the periodic sync) to bring in new or
    updated issues.
    """

    await _get_owned_repository(db, current_user, repository_id)

    issue_service = IssueService(db)

    issues, total_count = await issue_service.list_repository_issues(
        repository_id,
        state=state,
        search=search,
        page=page,
        per_page=per_page,
    )

    total_pages = math.ceil(total_count / per_page) if total_count else 0

    return IssueListResponse(
        issues=[
            IssueResponse.model_validate(issue) for issue in issues
        ],
        pagination=IssuePaginationMeta(
            page=page,
            per_page=per_page,
            total_count=total_count,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        ),
    )


@router.get(
    "/repositories/{repository_id}/issues/{issue_number}",
    response_model=IssueResponse,
    summary="Get a single synced issue",
)
async def get_repository_issue(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> IssueResponse:
    """Return a single issue already synced into DevPilot."""

    await _get_owned_repository(db, current_user, repository_id)

    issue_service = IssueService(db)

    issue = await issue_service.get_by_repository_and_number(
        repository_id,
        issue_number,
    )

    if issue is None:
        raise AppException(
            message=(
                "Issue not found. It may not have been synced yet — "
                "try running a sync for this repository."
            ),
            status_code=404,
            code="ISSUE_NOT_FOUND",
        )

    return IssueResponse.model_validate(issue)


@router.get(
    "/repositories/{repository_id}/issues/{issue_number}/comments",
    response_model=IssueCommentListResponse,
    summary="List comments on an issue (read live from GitHub)",
)
async def list_issue_comments(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
) -> IssueCommentListResponse:
    """Return comments on an issue.

    Comments aren't persisted yet (that lands with the AI analysis
    work), so this reads through to GitHub live on every call.
    """

    repository, github_account = await _get_owned_repository(
        db, current_user, repository_id
    )

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        fetcher = IssueFetcher(github_client)

        result = await fetcher.list_issue_comments(
            repository.owner,
            repository.name,
            issue_number,
            page=page,
            per_page=per_page,
        )

        return IssueCommentListResponse(
            comments=[
                IssueCommentResponse(
                    id=comment["id"],
                    body=comment.get("body"),
                    author_login=(comment.get("user") or {}).get(
                        "login"
                    ),
                    html_url=comment.get("html_url"),
                    created_at=comment.get("created_at"),
                    updated_at=comment.get("updated_at"),
                )
                for comment in result.comments
            ],
            pagination=GitHubPaginationMeta(
                has_next=result.pagination.has_next,
                has_previous=result.pagination.has_previous,
                next=result.pagination.next,
                previous=result.pagination.prev,
                first=result.pagination.first,
                last=result.pagination.last,
            ),
        )
    finally:
        await github_client.close()


async def _get_synced_issue(
    db: AsyncSession,
    repository_id: uuid.UUID,
    issue_number: int,
):
    """Look up a synced Issue row, or raise the standard 404 for it.

    Shared by the analysis endpoints below with `get_repository_issue`
    above, so the "not synced yet" message stays consistent wherever
    a caller needs an Issue row rather than live GitHub data.
    """

    issue_service = IssueService(db)

    issue = await issue_service.get_by_repository_and_number(
        repository_id,
        issue_number,
    )

    if issue is None:
        raise AppException(
            message=(
                "Issue not found. It may not have been synced yet — "
                "try running a sync for this repository."
            ),
            status_code=404,
            code="ISSUE_NOT_FOUND",
        )

    return issue


@router.post(
    "/repositories/{repository_id}/issues/{issue_number}/analyze",
    response_model=IssueAnalysisResponse,
    summary="Run a new AI analysis of an issue",
)
async def analyze_repository_issue(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> IssueAnalysisResponse:
    """Run the Issue Analyzer agent against a synced issue.

    This is the API entry point for the Day 17 flow: GitHub Issue (via
    the synced `Issue` row) → this endpoint → `IssueAnalysisService` →
    the `ai/` engine → a new `IssueAnalysis` row in PostgreSQL.

    Comments are fetched live from GitHub to enrich the agent's
    context, best-effort — if that call fails (rate limit, transient
    network error), analysis proceeds on the issue body alone rather
    than failing the whole request over optional context.
    """

    repository, github_account = await _get_owned_repository(
        db, current_user, repository_id
    )

    issue = await _get_synced_issue(db, repository_id, issue_number)

    comments: list[IssueComment] = []

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        fetcher = IssueFetcher(github_client)

        comment_page = await fetcher.list_issue_comments(
            repository.owner,
            repository.name,
            issue_number,
            per_page=100,
        )

        comments = [
            IssueComment(
                author_login=(comment.get("user") or {}).get("login"),
                body=comment.get("body") or "",
            )
            for comment in comment_page.comments
        ]
    except Exception:
        logger.warning(
            "Could not fetch comments for issue #%s on %s/%s; "
            "analyzing without them.",
            issue_number,
            repository.owner,
            repository.name,
            exc_info=True,
        )
    finally:
        await github_client.close()

    analysis_service = IssueAnalysisService(db)

    analysis = await analysis_service.analyze_issue(
        repository,
        issue,
        comments=comments,
    )

    await db.commit()

    return IssueAnalysisResponse.model_validate(analysis)


@router.get(
    "/repositories/{repository_id}/issues/{issue_number}/analysis",
    response_model=IssueAnalysisResponse,
    summary="Get the most recent AI analysis of an issue",
)
async def get_latest_issue_analysis(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> IssueAnalysisResponse:
    """Return the most recent analysis run for this issue."""

    await _get_owned_repository(db, current_user, repository_id)

    issue = await _get_synced_issue(db, repository_id, issue_number)

    analysis_service = IssueAnalysisService(db)

    analysis = await analysis_service.get_latest_analysis(issue.id)

    if analysis is None:
        raise AppException(
            message=(
                "This issue hasn't been analyzed yet — "
                "run an analysis first."
            ),
            status_code=404,
            code="ISSUE_ANALYSIS_NOT_FOUND",
        )

    return IssueAnalysisResponse.model_validate(analysis)


@router.get(
    "/repositories/{repository_id}/issues/{issue_number}/analyses",
    response_model=IssueAnalysisListResponse,
    summary="Get the full AI analysis history for an issue",
)
async def list_issue_analyses(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> IssueAnalysisListResponse:
    """Return every analysis run for this issue, most recent first."""

    await _get_owned_repository(db, current_user, repository_id)

    issue = await _get_synced_issue(db, repository_id, issue_number)

    analysis_service = IssueAnalysisService(db)

    analyses = await analysis_service.list_analyses(issue.id)

    return IssueAnalysisListResponse(
        analyses=[
            IssueAnalysisResponse.model_validate(analysis)
            for analysis in analyses
        ]
    )
