from __future__ import annotations
import asyncio

import logging
import math
import uuid
from typing import Literal

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ai.context.issue_context import IssueComment
from app.api.dependencies import CurrentUser, get_db
from app.core.exceptions import AppException
from app.models.github_account import GitHubAccount
from app.models.issue_analysis import AnalysisStatus
from app.models.repository import Repository
from app.models.user import User
from app.repositories.github_account_repository import (
    GitHubAccountRepository,
)
from app.services.engineering_plan_service import (
    EngineeringPlanApprovalError,
    EngineeringPlanService,
)
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)
from app.services.issue_analysis_service import IssueAnalysisService
from app.services.source_identity_service import SourceIdentityError, SourceIdentityService
from app.services.issue_service import IssueService
from app.services.issue_sync_service import IssueSyncService
from app.services.notification_service import NotificationService
from app.schemas.engineering_plan import (
    EngineeringPlanDecisionRequest,
    EngineeringPlanListResponse,
    EngineeringPlanResponse,
)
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
    IssueAnalysisRequest,
    IssueAnalysisListResponse,
    IssueAnalysisResponse,
    PrivateAIDataAuthorizationRequest,
    PrivateAIDataAuthorizationResponse,
)
from app.schemas.reporting import (
    ReusableKnowledgeContextResponse,
    ReusableKnowledgeSelectionRequest,
    SimilarSolutionListResponse,
)
from app.services.private_ai_authorization_service import (
    PRIVATE_AI_DATA_CATEGORIES,
    PrivateAIDataAuthorizationService,
    configured_ai_provider_identifier,
    configured_ai_provider_is_external,
)
from app.services.private_repository_access_service import PrivateRepositoryAccessService
from app.services.knowledge_reuse_service import KnowledgeReuseService
from github.issues.fetcher import IssueFetcher
from github.repositories.tree import RepositoryTreeFetcher
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubRateLimitError,
)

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
PriorityFilter = Literal["critical", "high", "medium", "low"]


def _safe_github_read_error(error: GitHubError) -> AppException:
    """Map provider failures to bounded messages without persisting payloads."""
    if isinstance(error, GitHubAuthenticationError):
        return AppException("GitHub authorization is no longer valid. Reconnect and retry.", 401, "GITHUB_REAUTHORIZATION_REQUIRED")
    if isinstance(error, GitHubRateLimitError):
        return AppException("GitHub rate limiting prevented this read. Retry after the provider window resets.", 429, "GITHUB_RATE_LIMITED")
    if isinstance(error, GitHubConnectionError):
        return AppException("GitHub could not be reached. Retry when the connection is available.", 503, "GITHUB_CONNECTION_UNAVAILABLE")
    if isinstance(error, (GitHubPermissionError, GitHubNotFoundError)):
        return AppException("GitHub did not authorize this repository operation. Reauthorize access and verify repository capabilities.", 403, "GITHUB_REPOSITORY_READ_DENIED")
    return AppException("GitHub could not complete the repository read.", 502, "GITHUB_READ_FAILED")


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

    return await PrivateRepositoryAccessService(db).require_owned_repository(
        current_user, repository_id
    )


def _require_repository_available(
    repository: Repository, github_account: GitHubAccount | None = None
) -> None:
    if repository.availability_status != "available":
        raise AppException(
            message="This repository is preserved as historical evidence, but current GitHub access is unavailable. Reauthorize and synchronize before starting new work.",
            status_code=409,
            code="GITHUB_REPOSITORY_UNAVAILABLE",
        )
    if repository.visibility.lower() == "private" and github_account is not None:
        scopes = {scope.lower() for scope in (github_account.granted_scopes or [])}
        if "repo" not in scopes or github_account.connection_status != "private_authorized":
            raise AppException(
                message="Private repository access requires GitHub reauthorization.",
                status_code=403,
                code="PRIVATE_REPOSITORY_SCOPE_REQUIRED",
            )


@router.get(
    "/issues",
    response_model=IssueListResponse,
    summary="List synced issues across owned repositories",
)
async def list_account_issues(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    state: Literal["open", "closed", "all"] = "open",
    search: str | None = Query(default=None, min_length=1),
    priority: PriorityFilter | None = None,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
) -> IssueListResponse:
    github_account = await GitHubAccountRepository(db).get_by_user_id(
        current_user.id
    )
    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    issues, total_count = await IssueService(db).list_account_issues(
        github_account.id,
        state=state,
        search=search,
        priority=priority,
        page=page,
        per_page=per_page,
    )
    total_pages = math.ceil(total_count / per_page) if total_count else 0
    return IssueListResponse(
        issues=[IssueResponse.model_validate(issue) for issue in issues],
        pagination=IssuePaginationMeta(
            page=page,
            per_page=per_page,
            total_count=total_count,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        ),
    )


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
    _require_repository_available(repository, github_account)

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
    except GitHubError as error:
        raise _safe_github_read_error(error) from error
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
    priority: PriorityFilter | None = None,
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
        priority=priority,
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
    _require_repository_available(repository, github_account)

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
    except GitHubError as error:
        raise _safe_github_read_error(error) from error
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
    "/repositories/{repository_id}/ai-disclosure",
    response_model=PrivateAIDataAuthorizationResponse,
    summary="Accept the private repository AI data disclosure",
)
async def authorize_private_ai_submission(
    repository_id: uuid.UUID,
    request: PrivateAIDataAuthorizationRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PrivateAIDataAuthorizationResponse:
    repository, account = await _get_owned_repository(db, current_user, repository_id)
    _require_repository_available(repository, account)
    record = await PrivateAIDataAuthorizationService(db).authorize(
        current_user, account, repository, accepted=request.accepted
    )
    await db.commit()
    return PrivateAIDataAuthorizationResponse(
        authorization_id=record.id,
        required=True,
        accepted=True,
        provider_identifier=record.provider_identifier,
        external_provider=True,
        data_categories=record.data_categories,
        repository_visibility=record.repository_visibility,
        accepted_at=record.created_at,
    )


@router.get(
    "/repositories/{repository_id}/ai-disclosure",
    response_model=PrivateAIDataAuthorizationResponse,
    summary="Read private repository AI disclosure status",
)
async def get_private_ai_disclosure(
    repository_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PrivateAIDataAuthorizationResponse:
    repository, account = await _get_owned_repository(db, current_user, repository_id)
    record = await PrivateAIDataAuthorizationService(db).latest(current_user, account, repository)
    return PrivateAIDataAuthorizationResponse(
        authorization_id=record.id if record else None,
        required=repository.visibility.lower() == "private" and configured_ai_provider_is_external(),
        accepted=record is not None or repository.visibility.lower() != "private" or not configured_ai_provider_is_external(),
        provider_identifier=configured_ai_provider_identifier(),
        external_provider=configured_ai_provider_is_external(),
        data_categories=record.data_categories if record else PRIVATE_AI_DATA_CATEGORIES,
        repository_visibility=repository.visibility,
        accepted_at=record.created_at if record else None,
    )


@router.get(
    "/repositories/{repository_id}/issues/{issue_number}/similar-solutions",
    response_model=SimilarSolutionListResponse,
    summary="Find deterministic reviewed solutions for similar issues",
)
async def find_similar_issue_solutions(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=5, ge=1, le=10),
) -> SimilarSolutionListResponse:
    repository, github_account = await _get_owned_repository(db, current_user, repository_id)
    _require_repository_available(repository, github_account)
    issue = await _get_synced_issue(db, repository_id, issue_number)
    latest = await IssueAnalysisService(db).get_latest_analysis(issue.id)
    candidates = await KnowledgeReuseService(db).similar(
        user_id=current_user.id,
        repository=repository,
        issue=issue,
        source_branch=latest.source_branch if latest else None,
        source_revision=latest.source_revision if latest else None,
        limit=limit,
    )
    return SimilarSolutionListResponse(
        issue_id=issue.id,
        repository_id=repository.id,
        candidates=candidates,
        limit=limit,
        minimum_semantic_score=KnowledgeReuseService.MIN_SEMANTIC_SCORE,
    )


@router.post(
    "/repositories/{repository_id}/issues/{issue_number}/reusable-context",
    response_model=ReusableKnowledgeContextResponse,
    summary="Explicitly select reviewed solution context without running AI",
)
async def select_reusable_issue_context(
    repository_id: uuid.UUID,
    issue_number: int,
    request: ReusableKnowledgeSelectionRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ReusableKnowledgeContextResponse:
    repository, github_account = await _get_owned_repository(db, current_user, repository_id)
    _require_repository_available(repository, github_account)
    issue = await _get_synced_issue(db, repository_id, issue_number)
    latest = await IssueAnalysisService(db).get_latest_analysis(issue.id)
    selected, reusable, characters = await KnowledgeReuseService(db).select(
        user_id=current_user.id,
        repository=repository,
        issue=issue,
        knowledge_ids=request.knowledge_ids,
        source_branch=latest.source_branch if latest else None,
        source_revision=latest.source_revision if latest else None,
    )
    return ReusableKnowledgeContextResponse(
        issue_id=issue.id,
        repository_id=repository.id,
        selected=selected,
        reusable_knowledge=reusable,
        context_characters=characters,
    )


@router.post(
    "/repositories/{repository_id}/issues/{issue_number}/analyze",
    response_model=IssueAnalysisResponse,
    summary="Run a new AI analysis of an issue",
)
async def analyze_repository_issue(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    request: IssueAnalysisRequest | None = Body(default=None),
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
    _require_repository_available(repository, github_account)

    authorization = await PrivateAIDataAuthorizationService(db).require(
        request.private_ai_authorization_id if request else None,
        current_user,
        github_account,
        repository,
    )

    issue = await _get_synced_issue(db, repository_id, issue_number)

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        source_identity = await SourceIdentityService(db).resolve(repository, github_client)
    except SourceIdentityError as error:
        await github_client.close()
        raise AppException(
            message=str(error), status_code=409, code="SOURCE_BRANCH_UNAVAILABLE"
        ) from error
    except GitHubError as error:
        await github_client.close()
        raise _safe_github_read_error(error) from error
    except Exception as error:
        await github_client.close()
        raise AppException(
            message="The pinned repository source could not be verified.",
            status_code=502,
            code="SOURCE_IDENTITY_VERIFICATION_FAILED",
        ) from error

    comments: list[IssueComment] = []
    reusable_knowledge: list[dict] = []
    if request and request.reusable_knowledge_ids:
        _, reusable_knowledge, _ = await KnowledgeReuseService(db).select(
            user_id=current_user.id,
            repository=repository,
            issue=issue,
            knowledge_ids=request.reusable_knowledge_ids,
            source_branch=source_identity.branch,
            source_revision=source_identity.revision,
        )
    try:
        fetcher = IssueFetcher(github_client)

        comment_page = await asyncio.wait_for(fetcher.list_issue_comments(
            repository.owner,
            repository.name,
            issue_number,
            per_page=100,
        ), timeout=10)

        comments = [
            IssueComment(
                author_login=(comment.get("user") or {}).get("login"),
                body=comment.get("body") or "",
            )
            for comment in comment_page.comments
        ]
    except (GitHubAuthenticationError, GitHubPermissionError, GitHubNotFoundError) as error:
        # A private analysis may use optional comments only after current
        # repository access has been established. Revocation is not a
        # best-effort condition and must stop the submission.
        if repository.visibility.lower() == "private":
            raise _safe_github_read_error(error) from error
        logger.warning(
            "Could not fetch optional issue comments for repository_id=%s; analyzing without them.",
            repository.id,
        )
    except Exception:
        logger.warning(
            "Could not fetch optional issue comments for repository_id=%s; analyzing without them.",
            repository.id,
        )
    finally:
        await github_client.close()

    analysis_service = IssueAnalysisService(db)

    analysis = await analysis_service.analyze_issue(
        repository,
        issue,
        comments=comments,
        source_branch=source_identity.branch,
        source_revision=source_identity.revision,
        private_ai_authorization_id=authorization.id if authorization else None,
        reusable_knowledge=reusable_knowledge,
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


async def _get_completed_analysis_for_plan(
    db: AsyncSession,
    issue_id: uuid.UUID,
    analysis_id: uuid.UUID | None,
):
    """Resolve the IssueAnalysis an engineering plan should be built
    from — either a specific one the caller asked for, or the issue's
    latest, and confirm it's actually usable as plan input.
    """

    analysis_service = IssueAnalysisService(db)

    if analysis_id is not None:
        analysis = await analysis_service.get_by_id(analysis_id)

        if analysis is None or analysis.issue_id != issue_id:
            raise AppException(
                message="Analysis not found for this issue.",
                status_code=404,
                code="ISSUE_ANALYSIS_NOT_FOUND",
            )
    else:
        analysis = await analysis_service.get_latest_analysis(issue_id)

        if analysis is None:
            raise AppException(
                message=(
                    "This issue hasn't been analyzed yet — run an "
                    "analysis before generating an engineering plan."
                ),
                status_code=404,
                code="ISSUE_ANALYSIS_NOT_FOUND",
            )

    if analysis.status != AnalysisStatus.COMPLETED.value:
        raise AppException(
            message=(
                "The referenced analysis did not complete "
                "successfully, so a plan can't be generated from it. "
                "Run a new analysis, or pass a different analysis_id."
            ),
            status_code=400,
            code="ISSUE_ANALYSIS_NOT_COMPLETED",
        )

    return analysis


@router.post(
    "/repositories/{repository_id}/issues/{issue_number}/engineering-plan",
    response_model=EngineeringPlanResponse,
    summary="Generate a new engineering plan from an issue analysis",
)
async def generate_engineering_plan(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    analysis_id: uuid.UUID | None = Query(
        default=None,
        description=(
            "Which analysis to build the plan from. Defaults to the "
            "issue's most recent completed analysis if omitted."
        ),
    ),
    regenerate: bool = Query(
        default=False,
        description=(
            "Create a new append-only plan version even when this analysis "
            "already has a saved plan. Reserved for an explicit user action."
        ),
    ),
) -> EngineeringPlanResponse:
    """Run the Engineering Planner agent against an issue analysis.

    This is the API entry point for the Day 19 flow: Issue Analysis
    (a completed `IssueAnalysis` row) → this endpoint →
    `EngineeringPlanService` → the `ai/` engine (generation +
    validation) → a new `EngineeringPlan` row in PostgreSQL.

    Ordinary generation is idempotent for an analysis: if a saved plan
    already exists, it is returned without constructing an AI provider.
    Explicit ``regenerate=true`` creates a new append-only version and
    preserves every prior plan and approval decision.
    """

    repository, github_account = await _get_owned_repository(
        db, current_user, repository_id
    )
    _require_repository_available(repository, github_account)

    issue = await _get_synced_issue(db, repository_id, issue_number)

    analysis = await _get_completed_analysis_for_plan(
        db, issue.id, analysis_id
    )

    await PrivateAIDataAuthorizationService(db).require(
        analysis.private_ai_authorization_id,
        current_user,
        github_account,
        repository,
    )

    plan_service = EngineeringPlanService(db)

    if not analysis.source_branch or not analysis.source_revision:
        raise AppException(
            message="This analysis has no verified repository source identity. Run a new analysis before generating a plan.",
            status_code=409,
            code="ANALYSIS_SOURCE_IDENTITY_MISSING",
        )

    existing = await plan_service.get_latest_plan_for_analysis(analysis.id)
    if existing is not None and not regenerate:
        return EngineeringPlanResponse.model_validate(existing)

    github_client = GitHubAccountClientService.create_client(github_account)
    try:
        repository_paths, _ = await RepositoryTreeFetcher(github_client).list_paths(
            repository.owner, repository.name, analysis.source_revision
        )
    except Exception as error:
        raise AppException(
            message="The pinned repository revision could not be read. Run a new analysis after verifying repository access.",
            status_code=409,
            code="ANALYSIS_SOURCE_REVISION_UNAVAILABLE",
        ) from error
    finally:
        await github_client.close()

    try:
        plan = await plan_service.generate_plan(
            repository, issue, analysis, regenerate=regenerate,
            repository_paths=repository_paths,
        )
    except EngineeringPlanApprovalError as error:
        raise AppException(message=str(error), status_code=400, code="ENGINEERING_PLAN_STALE_ANALYSIS") from error

    await db.commit()

    return EngineeringPlanResponse.model_validate(plan)


@router.get(
    "/repositories/{repository_id}/issues/{issue_number}/engineering-plan",
    response_model=EngineeringPlanResponse,
    summary="Get the most recent engineering plan for an issue",
)
async def get_latest_engineering_plan(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> EngineeringPlanResponse:
    """Return the most recent plan generated for this issue."""

    await _get_owned_repository(db, current_user, repository_id)

    issue = await _get_synced_issue(db, repository_id, issue_number)

    plan_service = EngineeringPlanService(db)

    plan = await plan_service.get_latest_plan(issue.id)

    if plan is None:
        raise AppException(
            message=(
                "This issue doesn't have an engineering plan yet — "
                "generate one first."
            ),
            status_code=404,
            code="ENGINEERING_PLAN_NOT_FOUND",
        )

    return EngineeringPlanResponse.model_validate(plan)


@router.get(
    "/repositories/{repository_id}/issues/{issue_number}/engineering-plans",
    response_model=EngineeringPlanListResponse,
    summary="Get the full engineering plan history for an issue",
)
async def list_engineering_plans(
    repository_id: uuid.UUID,
    issue_number: int,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> EngineeringPlanListResponse:
    """Return every plan generated for this issue, most recent first."""

    await _get_owned_repository(db, current_user, repository_id)

    issue = await _get_synced_issue(db, repository_id, issue_number)

    plan_service = EngineeringPlanService(db)

    plans = await plan_service.list_plans(issue.id)

    return EngineeringPlanListResponse(
        plans=[
            EngineeringPlanResponse.model_validate(plan)
            for plan in plans
        ]
    )


async def _get_own_plan_for_issue(
    db: AsyncSession,
    issue_id: uuid.UUID,
    plan_id: uuid.UUID,
):
    """Look up an EngineeringPlan and confirm it belongs to this issue.

    Shared by the approve/reject endpoints below.
    """

    plan_service = EngineeringPlanService(db)

    plan = await plan_service.get_by_id(plan_id)

    if plan is None or plan.issue_id != issue_id:
        raise AppException(
            message="Engineering plan not found for this issue.",
            status_code=404,
            code="ENGINEERING_PLAN_NOT_FOUND",
        )

    return plan_service, plan


@router.post(
    "/repositories/{repository_id}/issues/{issue_number}"
    "/engineering-plan/{plan_id}/approve",
    response_model=EngineeringPlanResponse,
    summary="Approve an engineering plan",
)
async def approve_engineering_plan(
    repository_id: uuid.UUID,
    issue_number: int,
    plan_id: uuid.UUID,
    current_user: CurrentUser,
    request: EngineeringPlanDecisionRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> EngineeringPlanResponse:
    """Approve a plan — the human decision checkpoint between AI
    planning and AI execution. Recording the decision is all Day 20
    does; handing off to an actual execution stage is future work.
    """

    await _get_owned_repository(db, current_user, repository_id)
    issue = await _get_synced_issue(db, repository_id, issue_number)

    plan_service, plan = await _get_own_plan_for_issue(db, issue.id, plan_id)

    try:
        approved = await plan_service.approve_plan(
            plan, actor_user_id=current_user.id,
            rationale=request.rationale if request else None,
        )
    except EngineeringPlanApprovalError as error:
        raise AppException(
            message=str(error),
            status_code=400,
            code="ENGINEERING_PLAN_NOT_DECIDABLE",
        ) from error

    await NotificationService(db).emit(
        current_user.id,
        event_key=f"plan:{approved.id}:approved",
        kind="plan_approved",
        title="Engineering plan approved",
        message=f"Plan for issue #{issue.number} was approved and is ready for workflow execution.",
        resource_url=f"/issues/{repository_id}/{issue.number}/engineering-plan",
        repository_id=repository_id,
    )
    await db.commit()

    return EngineeringPlanResponse.model_validate(approved)


@router.post(
    "/repositories/{repository_id}/issues/{issue_number}"
    "/engineering-plan/{plan_id}/reject",
    response_model=EngineeringPlanResponse,
    summary="Reject an engineering plan",
)
async def reject_engineering_plan(
    repository_id: uuid.UUID,
    issue_number: int,
    plan_id: uuid.UUID,
    current_user: CurrentUser,
    request: EngineeringPlanDecisionRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> EngineeringPlanResponse:
    """Reject a plan. This never deletes or modifies the plan's
    content, the analysis it came from, or the issue — it only
    records the decision, so the issue and its analysis remain exactly
    as they were for the user to review or regenerate from.
    """

    await _get_owned_repository(db, current_user, repository_id)
    issue = await _get_synced_issue(db, repository_id, issue_number)

    plan_service, plan = await _get_own_plan_for_issue(db, issue.id, plan_id)

    try:
        rejected = await plan_service.reject_plan(
            plan, actor_user_id=current_user.id,
            rationale=request.rationale if request else None,
        )
    except EngineeringPlanApprovalError as error:
        raise AppException(
            message=str(error),
            status_code=400,
            code="ENGINEERING_PLAN_NOT_DECIDABLE",
        ) from error

    await NotificationService(db).emit(
        current_user.id,
        event_key=f"plan:{rejected.id}:rejected",
        kind="plan_rejected",
        title="Engineering plan rejected",
        message=f"Plan for issue #{issue.number} was rejected.",
        resource_url=f"/issues/{repository_id}/{issue.number}/engineering-plan",
        repository_id=repository_id,
    )
    await db.commit()

    return EngineeringPlanResponse.model_validate(rejected)
