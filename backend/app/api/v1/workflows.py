from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ai.graph.state import STAGE_DEFINITIONS, coding_stage_status
from ai.agents.task_breakdown.execution import execution_method
from app.api.dependencies import CurrentUser, get_db
from app.api.v1.issues import _get_owned_repository, _get_synced_issue, _require_repository_available
from app.core.exceptions import AppException
from app.models.workflow import WorkflowRun
from app.repositories.github_account_repository import GitHubAccountRepository
from app.schemas.workflow import (
    WorkflowEventResponse,
    PostChangeRequest,
    WorkflowRunListResponse,
    WorkflowRunResponse,
    WorkflowStageResponse,
    WorkflowStartRequest,
    ScopeRevisionRequest,
    TaskExecutionRequest,
    WorkflowTaskResponse,
)
from app.schemas.engineering_plan import EngineeringPlanResponse
from app.schemas.publication import (
    DocumentationDraftRequest,
    DocumentationDraftResponse,
    PublicationApprovalRequest,
    PublicationExecuteRequest,
    PublicationLifecycleResponse,
    PublicationPrepareRequest,
    PublicationResponse,
    ReviewDecisionRequest,
    ReviewDecisionResponse,
)
from app.services.engineering_plan_service import EngineeringPlanApprovalError, EngineeringPlanService
from app.services.issue_analysis_service import IssueAnalysisService
from app.services.private_ai_authorization_service import PrivateAIDataAuthorizationService
from app.services.notification_service import NotificationService
from app.services.workflow_service import (
    WorkflowCancelError,
    WorkflowPostChangeError,
    WorkflowService,
    WorkflowStartError,
    WorkflowTaskError,
)
from app.services.publication_service import PublicationLifecycleError, PublicationService
from app.services.workflow_lifecycle import effective_completed_at, effective_status, milestone_payload

router = APIRouter(prefix="/workflows", tags=["AI Workflows"])


def _publication_lifecycle_response(state: dict[str, Any]) -> PublicationLifecycleResponse:
    review = state.get("review")
    draft = state.get("documentation")
    publication = state.get("publication")
    return PublicationLifecycleResponse(
        proposal_digest=state.get("proposal_digest"),
        ready=state.get("ready", False),
        blockers=state.get("blockers", []),
        changed_files=state.get("changed_files", []),
        testing_status=state.get("testing_status"),
        review=ReviewDecisionResponse(
            id=review.id, decision=review.decision, rationale=review.rationale,
            reviewer_user_id=review.reviewer_user_id, proposal_digest=review.proposal_digest,
            created_at=review.created_at, updated_at=review.updated_at,
        ) if review else None,
        documentation=DocumentationDraftResponse(
            id=draft.id, version=draft.version, proposal_digest=draft.proposal_digest,
            pr_title=draft.pr_title, pr_description=draft.pr_description, changelog=draft.changelog,
            implementation_notes=draft.implementation_notes, testing_summary=draft.testing_summary,
            review_summary=draft.review_summary, known_limitations=draft.known_limitations,
            created_at=draft.created_at, updated_at=draft.updated_at,
        ) if draft else None,
        publication=PublicationResponse(
            id=publication.id, status=publication.status, approval_digest=publication.approval_digest,
            documentation_version=publication.documentation_version,
            source_repository=publication.source_repository, base_branch=publication.base_branch,
            base_sha=publication.base_sha, head_branch=publication.head_branch,
            commit_message=publication.commit_message,
            tests_not_run_acknowledged=publication.tests_not_run_acknowledged,
            approved_at=publication.approved_at, commit_sha=publication.commit_sha,
            branch_sha=publication.branch_sha, pr_number=publication.pr_number,
            pr_url=publication.pr_url, error_code=publication.error_code,
            error_message=publication.error_message, created_at=publication.created_at,
            updated_at=publication.updated_at,
        ) if publication else None,
    )


def _raise_publication(error: PublicationLifecycleError) -> None:
    raise AppException(message=str(error), status_code=error.status_code, code=error.code) from error


def _task_to_response(task: dict[str, Any]) -> WorkflowTaskResponse:
    """Normalize persisted task formats without upgrading stored workflow data."""
    task_data = dict(task)
    if execution_method(task_data) == "repository_inspection":
        task_data["agent"] = "repository_inspection"
    branch = task_data.get("branch")

    if isinstance(branch, str):
        branch_name = branch.strip()
        task_data["branch"] = (
            {
                "name": branch_name,
                "status": "legacy_unverified",
                "created": False,
                "verified": False,
            }
            if branch_name
            else None
        )
    elif branch is not None and not isinstance(branch, dict):
        task_data["branch"] = None

    return WorkflowTaskResponse(**task_data)


def _to_response(run: WorkflowRun) -> WorkflowRunResponse:
    stages = []
    task_ids = {task.get("id") for task in run.tasks}

    for stage, label, agent in STAGE_DEFINITIONS:
        stage_events = [e for e in run.events if e.stage == stage.value]
        status = run.stage_status.get(stage.value, "pending")
        if stage.value == "coding":
            status = coding_stage_status(run.tasks, status)
        stages.append(
            WorkflowStageResponse(
                key=stage.value,
                label=label,
                agent=agent,
                status=status,
                started_at=stage_events[0].created_at if stage_events else None,
                finished_at=stage_events[-1].created_at if stage_events and status in {"completed", "failed", "skipped"} else None,
            )
        )

    milestones = milestone_payload(run)
    return WorkflowRunResponse(
        id=run.id,
        repository_id=run.repository_id,
        repository_full_name=run.repository.full_name,
        issue_id=run.issue_id,
        issue_number=run.issue.number,
        issue_title=run.issue.title,
        plan_id=run.plan_id,
        source_branch=(run.context or {}).get("source_branch"),
        source_revision=(run.context or {}).get("source_revision"),
        status=effective_status(run),
        current_stage=run.current_stage,
        current_task_id=run.current_task_id,
        stages=stages,
        tasks=[_task_to_response(task) for task in run.tasks],
        repository_understanding=(run.context or {}).get("repository_understanding"),
        post_change=(run.context or {}).get("post_change"),
        errors=run.errors,
        events=[
            WorkflowEventResponse(
                sequence=e.sequence,
                task_id=(
                    e.data["task_id"]
                    if isinstance((e.data or {}).get("task_id"), str)
                    and e.data["task_id"] in task_ids else None
                ),
                stage=e.stage,
                agent=e.agent,
                status=e.status,
                message=e.message,
                created_at=e.created_at,
            )
            for e in run.events
        ],
        created_at=run.created_at,
        updated_at=run.updated_at,
        completed_at=effective_completed_at(run),
        lifecycle_phase=milestones["phase"],
        coding_status=milestones["coding_status"],
        downstream_status=milestones["downstream_status"],
        publication_status=milestones["publication_status"],
        coding_completed_at=milestones["coding_completed_at"],
        downstream_completed_at=milestones["downstream_completed_at"],
        publication_completed_at=milestones["publication_completed_at"],
        lifecycle_legacy_derived=milestones["legacy_derived"],
    )


async def _get_owned_run(db: AsyncSession, user, run_id: uuid.UUID):
    service = WorkflowService(db)
    run = await service.get_run(run_id)

    if run is None:
        raise AppException(
            message="Workflow not found.", status_code=404, code="WORKFLOW_NOT_FOUND"
        )

    await _get_owned_repository(db, user, run.repository_id)  # ownership check
    return service, run


@router.post("", response_model=WorkflowRunResponse, summary="Start the AI workflow for an approved plan")
async def start_workflow(
    request: WorkflowStartRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunResponse:
    repository, github_account = await _get_owned_repository(
        db, current_user, request.repository_id
    )
    _require_repository_available(repository, github_account)
    issue = await _get_synced_issue(db, request.repository_id, request.issue_number)

    plan_service = EngineeringPlanService(db)

    if request.plan_id is not None:
        plan = await plan_service.get_by_id(request.plan_id)
        if plan is not None and plan.issue_id != issue.id:
            plan = None
    else:
        plan = await plan_service.get_latest_plan(issue.id)

    if plan is None:
        raise AppException(
            message="Engineering plan not found for this issue.",
            status_code=404,
            code="ENGINEERING_PLAN_NOT_FOUND",
        )

    analysis = await IssueAnalysisService(db).get_by_id(plan.analysis_id)

    if analysis is None:
        raise AppException(
            message="The approved plan has no saved source analysis.",
            status_code=409,
            code="WORKFLOW_ANALYSIS_MISSING",
        )
    await PrivateAIDataAuthorizationService(db).require(
        analysis.private_ai_authorization_id,
        current_user,
        github_account,
        repository,
    )

    try:
        run = await WorkflowService(db).start_run(
            repository, github_account, issue, plan, analysis,
            request_id=str(request.request_id) if request.request_id else None,
        )
    except WorkflowStartError as error:
        raise AppException(
            message=str(error), status_code=400, code="WORKFLOW_PLAN_NOT_APPROVED"
        ) from error

    if run.status == "failed":
        await NotificationService(db).emit(
            current_user.id,
            event_key=f"workflow:{run.id}:failed",
            kind="workflow_failed",
            title="AI workflow failed",
            message=f"Workflow for issue #{issue.number} failed before task execution.",
            resource_url=f"/issues/{repository.id}/{issue.number}/workflow?runId={run.id}",
            repository_id=repository.id,
        )
    await db.commit()

    return _to_response(run)


@router.get("", response_model=WorkflowRunListResponse, summary="List my AI workflow runs")
async def list_workflows(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    repository_id: uuid.UUID | None = Query(default=None),
    issue_number: int | None = Query(default=None),
) -> WorkflowRunListResponse:
    github_account = await GitHubAccountRepository(db).get_by_user_id(current_user.id)

    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    issue_id = None

    if issue_number is not None:
        if repository_id is None:
            raise AppException(
                message="repository_id is required with issue_number.",
                status_code=400,
                code="WORKFLOW_FILTER_INVALID",
            )

        await _get_owned_repository(db, current_user, repository_id)
        issue_id = (await _get_synced_issue(db, repository_id, issue_number)).id

    runs = await WorkflowService(db).list_runs(github_account.id, issue_id)

    if repository_id is not None:
        runs = [run for run in runs if run.repository_id == repository_id]

    return WorkflowRunListResponse(runs=[_to_response(run) for run in runs])


@router.get("/{run_id}", response_model=WorkflowRunResponse, summary="Get one AI workflow run")
async def get_workflow(
    run_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    return _to_response(run)


@router.post(
    "/{run_id}/scope-revision",
    response_model=EngineeringPlanResponse,
    summary="Create a reviewable plan version from saved repository path evidence",
)
async def create_scope_revision(
    run_id: uuid.UUID,
    request: ScopeRevisionRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> EngineeringPlanResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    plan_service = EngineeringPlanService(db)
    source_plan = await plan_service.get_by_id(run.plan_id)
    if source_plan is None:
        raise AppException(message="Engineering plan not found.", status_code=404, code="ENGINEERING_PLAN_NOT_FOUND")
    evidence = {
        task.get("id", ""): task.get("scope_resolutions", [])
        for task in run.tasks if isinstance(task, dict)
    }
    try:
        revised = await plan_service.create_scope_revision(source_plan, evidence, request.selections)
    except EngineeringPlanApprovalError as error:
        raise AppException(message=str(error), status_code=400, code="TASK_SCOPE_REVISION_REQUIRED") from error
    await db.commit()
    return EngineeringPlanResponse.model_validate(revised)


@router.post("/{run_id}/cancel", response_model=WorkflowRunResponse, summary="Cancel an AI workflow run")
async def cancel_workflow(
    run_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunResponse:
    service, run = await _get_owned_run(db, current_user, run_id)

    try:
        cancelled = await service.cancel_run(run)
    except WorkflowCancelError as error:
        raise AppException(
            message=str(error), status_code=400, code="WORKFLOW_NOT_CANCELLABLE"
        ) from error

    await db.commit()

    return _to_response(cancelled)


@router.post(
    "/{run_id}/tasks/{task_id}/execute",
    response_model=WorkflowRunResponse,
    summary="Generate and validate a proposed change for one eligible coding task",
)
async def execute_workflow_task(
    run_id: uuid.UUID,
    task_id: str,
    current_user: CurrentUser,
    request: TaskExecutionRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunResponse:
    service, run = await _get_owned_run(db, current_user, run_id)
    repository, github_account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, github_account)
    try:
        updated = await service.execute_task(
            run.id, task_id, github_account,
            request_id=str(request.request_id) if request and request.request_id else None,
        )
    except WorkflowTaskError as error:
        await service.record_task_rejection(run.id, task_id, github_account, error.code)
        await db.commit()
        raise AppException(
            message=str(error), status_code=error.status_code, code=error.code
        ) from error

    task = next((item for item in updated.tasks if item.get("id") == task_id), None)
    if task and task.get("status") in {"completed", "failed"}:
        outcome = task["status"]
        await NotificationService(db).emit(
            current_user.id,
            event_key=f"workflow:{updated.id}:task:{task_id}:{outcome}",
            kind=f"coding_task_{outcome}",
            title=f"Coding task {outcome}",
            message=f"Task {task_id} for issue #{updated.issue.number} {outcome}.",
            resource_url=f"/issues/{updated.repository_id}/{updated.issue.number}/workflow?runId={updated.id}",
            repository_id=updated.repository_id,
        )
    if updated.status in {"completed", "failed"}:
        await NotificationService(db).emit(
            current_user.id,
            event_key=f"workflow:{updated.id}:{updated.status}",
            kind=f"workflow_{updated.status}",
            title=f"AI workflow {updated.status}",
            message=f"Workflow for issue #{updated.issue.number} {updated.status}.",
            resource_url=f"/issues/{updated.repository_id}/{updated.issue.number}/workflow?runId={updated.id}",
            repository_id=updated.repository_id,
        )
    await db.commit()
    return _to_response(updated)


@router.post("/{run_id}/tasks/{task_id}/review-findings", response_model=WorkflowRunResponse)
async def review_inspection_findings(run_id: uuid.UUID, task_id: str, current_user: CurrentUser, db: AsyncSession = Depends(get_db)) -> WorkflowRunResponse:
    service, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    try:
        updated = await service.execute_task(run.id, task_id, account, review_findings=True)
    except WorkflowTaskError as error:
        raise AppException(message=str(error), status_code=error.status_code, code=error.code) from error
    await db.commit()
    return _to_response(updated)


@router.post(
    "/{run_id}/post-change",
    response_model=WorkflowRunResponse,
    summary="Run post-change impact, testing, review, and documentation agents",
)
async def run_post_change_agents(
    run_id: uuid.UUID,
    current_user: CurrentUser,
    request: PostChangeRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunResponse:
    service, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    try:
        updated = await service.run_post_change_agents(
            run.id,
            github_account=account,
            execute_tests=bool(request and request.execute_tests),
            request_id=str(request.request_id) if request and request.request_id else None,
        )
    except WorkflowPostChangeError as error:
        raise AppException(
            message=str(error), status_code=error.status_code, code=error.code
        ) from error

    post_change = (updated.context or {}).get("post_change") or {}
    outcome = post_change.get("status")
    if outcome in {"completed", "failed"}:
        await NotificationService(db).emit(
            current_user.id,
            event_key=f"workflow:{updated.id}:post-change:{outcome}",
            kind=f"workflow_post_change_{outcome}",
            title=f"Workflow validation {outcome}",
            message=f"Post-change agents for issue #{updated.issue.number} {outcome}.",
            resource_url=f"/issues/{updated.repository_id}/{updated.issue.number}/workflow?runId={updated.id}",
            repository_id=updated.repository_id,
        )
    await db.commit()
    return _to_response(updated)


@router.get("/{run_id}/publication", response_model=PublicationLifecycleResponse)
async def get_publication_lifecycle(
    run_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PublicationLifecycleResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    state = await PublicationService(db).lifecycle(run)
    return _publication_lifecycle_response(state)


@router.put("/{run_id}/publication/review", response_model=PublicationLifecycleResponse)
async def save_publication_review(
    run_id: uuid.UUID,
    request: ReviewDecisionRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PublicationLifecycleResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    service = PublicationService(db)
    try:
        await service.decide_review(run, current_user, request.decision, request.rationale)
    except PublicationLifecycleError as error:
        _raise_publication(error)
    await db.commit()
    return _publication_lifecycle_response(await service.lifecycle(run))


@router.put("/{run_id}/publication/documentation", response_model=PublicationLifecycleResponse)
async def save_publication_documentation(
    run_id: uuid.UUID,
    request: DocumentationDraftRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PublicationLifecycleResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    service = PublicationService(db)
    try:
        await service.save_draft(run, request)
    except PublicationLifecycleError as error:
        _raise_publication(error)
    await db.commit()
    return _publication_lifecycle_response(await service.lifecycle(run))


@router.post("/{run_id}/publication/prepare", response_model=PublicationLifecycleResponse)
async def prepare_publication(
    run_id: uuid.UUID,
    request: PublicationPrepareRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PublicationLifecycleResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    service = PublicationService(db)
    try:
        await service.prepare(run, current_user, account, request.commit_message)
    except PublicationLifecycleError as error:
        _raise_publication(error)
    await db.commit()
    return _publication_lifecycle_response(await service.lifecycle(run))


@router.post("/{run_id}/publication/approve", response_model=PublicationLifecycleResponse)
async def approve_publication(
    run_id: uuid.UUID,
    request: PublicationApprovalRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PublicationLifecycleResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    service = PublicationService(db)
    try:
        await service.approve(
            run, current_user, request.approval_digest, request.acknowledge_tests_not_run
        )
    except PublicationLifecycleError as error:
        _raise_publication(error)
    await db.commit()
    return _publication_lifecycle_response(await service.lifecycle(run))


@router.post("/{run_id}/publication/execute", response_model=PublicationLifecycleResponse)
async def execute_publication(
    run_id: uuid.UUID,
    request: PublicationExecuteRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PublicationLifecycleResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    service = PublicationService(db)
    try:
        publication = await service.publish(run, account, request.approval_digest)
    except PublicationLifecycleError as error:
        _raise_publication(error)
    if publication.status == "pr_created":
        await NotificationService(db).emit(
            current_user.id,
            event_key=f"workflow:{run.id}:publication:{publication.pr_number}",
            kind="workflow_published",
            title="Pull request created",
            message=f"DevPilot created pull request #{publication.pr_number} for issue #{run.issue.number}.",
            resource_url=f"/issues/{run.repository_id}/{run.issue.number}/workflow?runId={run.id}",
            repository_id=run.repository_id,
        )
    await db.commit()
    return _publication_lifecycle_response(await service.lifecycle(run))


@router.post("/{run_id}/publication/reconcile", response_model=PublicationLifecycleResponse)
async def reconcile_publication(
    run_id: uuid.UUID,
    request: PublicationExecuteRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PublicationLifecycleResponse:
    _, run = await _get_owned_run(db, current_user, run_id)
    repository, account = await _get_owned_repository(db, current_user, run.repository_id)
    _require_repository_available(repository, account)
    service = PublicationService(db)
    try:
        publication = await service.reconcile(run, account, request.approval_digest)
    except PublicationLifecycleError as error:
        _raise_publication(error)
    if publication.status == "pr_created":
        await NotificationService(db).emit(
            current_user.id,
            event_key=f"workflow:{run.id}:publication:{publication.pr_number}",
            kind="workflow_published",
            title="Pull request reconciled",
            message=f"DevPilot verified pull request #{publication.pr_number} for issue #{run.issue.number}.",
            resource_url=f"/issues/{run.repository_id}/{run.issue.number}/workflow?runId={run.id}",
            repository_id=run.repository_id,
        )
    await db.commit()
    return _publication_lifecycle_response(await service.lifecycle(run))
