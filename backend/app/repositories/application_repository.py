from __future__ import annotations

import uuid
from datetime import date, datetime, time, timezone

from sqlalchemy import asc, case, desc, func, literal, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.project_configuration import ProjectConfiguration
from app.models.repository import Repository
from app.models.workflow import WorkflowRun
from app.models.publication import WorkflowPublication


class ApplicationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    @staticmethod
    def _owned_repositories(user_id: uuid.UUID):
        return select(Repository.id).join(GitHubAccount).where(GitHubAccount.user_id == user_id)

    async def dashboard(self, user_id: uuid.UUID):
        owned = self._owned_repositories(user_id)
        repository_count = await self.db.scalar(select(func.count()).select_from(owned.subquery())) or 0
        issue_rows = (
            await self.db.execute(
                select(Issue.state, func.count(Issue.id))
                .where(Issue.repository_id.in_(owned))
                .group_by(Issue.state)
            )
        ).all()
        workflow_status = self._effective_status()
        workflow_rows = (
            await self.db.execute(
                select(workflow_status, func.count(WorkflowRun.id))
                .outerjoin(WorkflowPublication, WorkflowPublication.workflow_id == WorkflowRun.id)
                .where(WorkflowRun.repository_id.in_(owned))
                .group_by(workflow_status)
            )
        ).all()
        repositories = list((await self.db.execute(
            select(Repository).where(Repository.id.in_(owned)).order_by(Repository.updated_at.desc()).limit(3)
        )).scalars())
        issues = (await self.db.execute(
            select(Issue, Repository.full_name)
            .join(Repository, Repository.id == Issue.repository_id)
            .where(Issue.repository_id.in_(owned))
            .order_by(func.coalesce(Issue.github_updated_at, Issue.updated_at).desc())
            .limit(5)
        )).all()
        workflows = (await self.db.execute(
            select(WorkflowRun, Repository.full_name, Issue.number, Issue.title)
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .join(Issue, Issue.id == WorkflowRun.issue_id)
            .where(WorkflowRun.repository_id.in_(owned))
            .options(selectinload(WorkflowRun.publication))
            .order_by(WorkflowRun.created_at.desc())
            .limit(5)
        )).all()
        return repository_count, dict(issue_rows), dict(workflow_rows), repositories, issues, workflows

    async def reports(
        self,
        user_id: uuid.UUID,
        *,
        status: str | None,
        repository_id: uuid.UUID | None,
        date_from: date | None,
        date_to: date | None,
        search: str | None,
        sort_by: str,
        sort_direction: str,
        page: int,
        per_page: int,
    ):
        owned = self._owned_repositories(user_id)
        filters = [WorkflowRun.repository_id.in_(owned)]
        workflow_status = self._effective_status()
        if status:
            filters.append(workflow_status == status)
        if repository_id:
            filters.append(WorkflowRun.repository_id == repository_id)
        if date_from:
            filters.append(WorkflowRun.created_at >= datetime.combine(date_from, time.min, tzinfo=timezone.utc))
        if date_to:
            filters.append(WorkflowRun.created_at <= datetime.combine(date_to, time.max, tzinfo=timezone.utc))
        if search:
            escaped = search.replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            filters.append(or_(Issue.title.ilike(pattern, escape="\\"), Repository.full_name.ilike(pattern, escape="\\")))

        sort_columns = {
            "started": WorkflowRun.created_at,
            "updated": WorkflowRun.updated_at,
            "status": workflow_status,
            "issue": Issue.number,
        }
        sort_column = sort_columns[sort_by]
        ordering = asc(sort_column) if sort_direction == "asc" else desc(sort_column)

        total = await self.db.scalar(
            select(func.count(WorkflowRun.id))
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .join(Issue, Issue.id == WorkflowRun.issue_id)
            .outerjoin(WorkflowPublication, WorkflowPublication.workflow_id == WorkflowRun.id)
            .where(*filters)
        ) or 0
        rows = (await self.db.execute(
            select(WorkflowRun, Repository.full_name, Issue.number, Issue.title)
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .join(Issue, Issue.id == WorkflowRun.issue_id)
            .outerjoin(WorkflowPublication, WorkflowPublication.workflow_id == WorkflowRun.id)
            .where(*filters)
            .options(selectinload(WorkflowRun.publication))
            .order_by(ordering, WorkflowRun.id.asc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )).all()
        status_rows = (await self.db.execute(
            select(workflow_status, func.count(WorkflowRun.id))
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .join(Issue, Issue.id == WorkflowRun.issue_id)
            .outerjoin(WorkflowPublication, WorkflowPublication.workflow_id == WorkflowRun.id)
            .where(*filters)
            .group_by(workflow_status)
        )).all()
        aggregate_runs = list((await self.db.execute(
            select(
                workflow_status,
                WorkflowRun.current_stage,
                WorkflowRun.tasks,
                WorkflowRun.context,
                WorkflowRun.created_at,
                WorkflowRun.updated_at,
                case(
                    (WorkflowRun.lifecycle_phase.is_not(None), WorkflowRun.completed_at),
                    (WorkflowPublication.status == "pr_created", WorkflowPublication.updated_at),
                    (WorkflowRun.status.in_(("failed", "cancelled")), WorkflowRun.completed_at),
                    else_=None,
                ),
            )
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .join(Issue, Issue.id == WorkflowRun.issue_id)
            .outerjoin(WorkflowPublication, WorkflowPublication.workflow_id == WorkflowRun.id)
            .where(*filters)
        )).all())
        return rows, total, dict(status_rows), aggregate_runs

    async def settings(self, user_id: uuid.UUID):
        account = (await self.db.execute(
            select(GitHubAccount).where(GitHubAccount.user_id == user_id)
        )).scalar_one_or_none()
        if account is None:
            return None, []
        rows = (await self.db.execute(
            select(Repository, ProjectConfiguration)
            .outerjoin(ProjectConfiguration, ProjectConfiguration.repository_id == Repository.id)
            .where(Repository.github_account_id == account.id)
            .order_by(Repository.full_name.asc())
        )).all()
        return account, rows
    @staticmethod
    def _effective_status():
        post_change_status = WorkflowRun.context["post_change"]["status"].astext
        return case(
            (WorkflowRun.lifecycle_phase.is_not(None), WorkflowRun.status),
            (WorkflowPublication.status == "pr_created", literal("completed")),
            (WorkflowRun.status != "completed", WorkflowRun.status),
            (post_change_status == "completed", literal("awaiting_publication")),
            (post_change_status == "failed", literal("validation_failed")),
            else_=literal("coding_complete"),
        )
