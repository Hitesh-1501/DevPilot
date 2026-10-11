from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ai.graph.state import STAGE_DEFINITIONS
from app.api.dependencies import CurrentUser, get_db
from app.api.v1.issues import _get_owned_repository, _get_synced_issue
from app.core.exceptions import AppException
from app.models.workflow import WorkflowRun
from app.repositories.github_account_repository import GitHubAccountRepository
from app.schemas.workflow import (
    WorkflowEventResponse,
    WorkflowRunListResponse,
    WorkflowRunResponse,
    WorkflowStageResponse,
    WorkflowStartRequest,
    WorkflowTaskResponse,
)
from app.services.engineering_plan_service import EngineeringPlanService
from app.services.issue_analysis_service import IssueAnalysisService
from app.services.notification_service import NotificationService
from app.services.workflow_service import (
    WorkflowCancelError,
    WorkflowPostChangeError,
    WorkflowService,
    WorkflowStartError,
    WorkflowTaskError,
)

router = APIRouter(prefix="/workflows", tags=["AI Workflows"])


def _task_to_response(task: dict[str, Any]) -> WorkflowTaskResponse:
    """Normalize persisted task formats without upgrading stored workflow data."""
    task_data = dict(task)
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

    for stage, label, agent in STAGE_DEFINITIONS:
        stage_events = [e for e in run.events if e.stage == stage.value]
        stages.append(
            WorkflowStageResponse(
                key=stage.value,
                label=label,
                agent=agent,
                status=run.stage_status.get(stage.value, "pending"),
                started_at=stage_events[0].created_at if stage_events else None,
                finished_at=stage_events[-1].created_at if stage_events else None,
            )
        )

    return WorkflowRunResponse(
        id=run.id,
        repository_id=run.repository_id,
        repository_full_name=run.repository.full_name,
        issue_id=run.issue_id,
        issue_number=run.issue.number,
        issue_title=run.issue.title,
        plan_id=run.plan_id,
        status=run.status,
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
        completed_at=run.completed_at,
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

    try:
        run = await WorkflowService(db).start_run(
            repository, github_account, issue, plan, analysis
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
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunResponse:
    service, run = await _get_owned_run(db, current_user, run_id)
    _, github_account = await _get_owned_repository(db, current_user, run.repository_id)
    try:
        updated = await service.execute_task(run.id, task_id, github_account)
    except WorkflowTaskError as error:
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
        )
    if updated.status in {"completed", "failed"}:
        await NotificationService(db).emit(
            current_user.id,
            event_key=f"workflow:{updated.id}:{updated.status}",
            kind=f"workflow_{updated.status}",
            title=f"AI workflow {updated.status}",
            message=f"Workflow for issue #{updated.issue.number} {updated.status}.",
            resource_url=f"/issues/{updated.repository_id}/{updated.issue.number}/workflow?runId={updated.id}",
        )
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
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunResponse:
    service, run = await _get_owned_run(db, current_user, run_id)
    try:
        updated = await service.run_post_change_agents(run.id)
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
        )
    await db.commit()
    return _to_response(updated)
