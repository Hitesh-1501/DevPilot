from __future__ import annotations

import math
import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.application_repository import ApplicationRepository
from app.schemas.application import (
    DashboardIssue,
    DashboardRepository,
    DashboardResponse,
    Pagination,
    ReportListResponse,
    SettingsRepository,
    SettingsResponse,
    WorkflowSummary,
)


def _workflow_summary(row) -> WorkflowSummary:
    run, repository_name, issue_number, issue_title = row
    tasks = run.tasks or []
    post_change = (run.context or {}).get("post_change") or {}
    testing = post_change.get("testing") or {}
    review = post_change.get("review") or {}
    return WorkflowSummary(
        id=run.id,
        repository_id=run.repository_id,
        repository_full_name=repository_name,
        issue_number=issue_number,
        issue_title=issue_title,
        plan_id=run.plan_id,
        status=run.status,
        task_count=len(tasks),
        completed_tasks=sum(task.get("status") == "completed" for task in tasks),
        failed_tasks=sum(task.get("status") == "failed" for task in tasks),
        code_changes=sum(bool(task.get("code_change")) for task in tasks),
        validation_status=post_change.get("status"),
        test_status=testing.get("status"),
        review_findings=(
            len(review.get("findings") or []) if post_change.get("review") is not None else None
        ),
        created_at=run.created_at,
        updated_at=run.updated_at,
        completed_at=run.completed_at,
    )


class ApplicationService:
    def __init__(self, db: AsyncSession) -> None:
        self.repository = ApplicationRepository(db)

    async def dashboard(self, user_id: uuid.UUID) -> DashboardResponse:
        repository_count, issue_counts, workflow_counts, repositories, issues, workflows = (
            await self.repository.dashboard(user_id)
        )
        return DashboardResponse(
            repository_count=repository_count,
            issue_count=sum(issue_counts.values()),
            open_issue_count=issue_counts.get("open", 0),
            closed_issue_count=issue_counts.get("closed", 0),
            workflow_count=sum(workflow_counts.values()),
            workflow_status_counts=workflow_counts,
            recent_repositories=[DashboardRepository.model_validate({
                "id": item.id, "full_name": item.full_name, "description": item.description,
                "visibility": item.visibility, "default_branch": item.default_branch,
                "language": item.language, "updated_at": item.updated_at,
            }) for item in repositories],
            recent_issues=[DashboardIssue(
                repository_id=issue.repository_id, repository_full_name=repository_name,
                number=issue.number, title=issue.title, state=issue.state,
                updated_at=issue.github_updated_at or issue.updated_at,
            ) for issue, repository_name in issues],
            recent_workflows=[_workflow_summary(row) for row in workflows],
        )

    async def reports(self, user_id: uuid.UUID, **filters) -> ReportListResponse:
        rows, total, status_counts, terminal_rows = await self.repository.reports(user_id, **filters)
        page, per_page = filters["page"], filters["per_page"]
        pages = math.ceil(total / per_page) if total else 0
        terminal = len(terminal_rows)
        successful = sum(
            status == "completed"
            and bool(tasks)
            and all(
                task.get("status") == "completed" and bool(task.get("code_change"))
                for task in (tasks or [])
            )
            for status, tasks in terminal_rows
        )
        return ReportListResponse(
            runs=[_workflow_summary(row) for row in rows],
            status_counts=status_counts,
            successful_run_count=successful,
            terminal_run_count=terminal,
            success_rate_percent=(round(successful * 100 / terminal, 1) if terminal else None),
            pagination=Pagination(
                page=page, per_page=per_page, total_count=total, total_pages=pages,
                has_next=page < pages, has_previous=page > 1,
            ),
        )

    async def settings(self, user_id: uuid.UUID) -> SettingsResponse:
        account, rows = await self.repository.settings(user_id)
        return SettingsResponse(
            github_connected=account is not None,
            github_username=account.github_username if account else None,
            github_avatar_url=account.avatar_url if account else None,
            github_connected_at=account.connected_at if account else None,
            repositories=[SettingsRepository(
                id=repository.id,
                full_name=repository.full_name,
                default_branch=repository.default_branch,
                configured_branch=configuration.configured_branch if configuration else None,
                ai_analysis_enabled=configuration.ai_analysis_enabled if configuration else None,
                automatic_issue_analysis_enabled=(
                    configuration.automatic_issue_analysis_enabled if configuration else None
                ),
                draft_pull_requests_enabled=configuration.draft_pull_requests_enabled if configuration else None,
                workflow_notifications_enabled=(
                    configuration.workflow_notifications_enabled
                    if configuration else None
                ),
            ) for repository, configuration in rows],
        )
