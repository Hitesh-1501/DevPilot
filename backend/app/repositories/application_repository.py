from __future__ import annotations

import uuid
from datetime import date, datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.project_configuration import ProjectConfiguration
from app.models.repository import Repository
from app.models.workflow import WorkflowRun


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
        workflow_rows = (
            await self.db.execute(
                select(WorkflowRun.status, func.count(WorkflowRun.id))
                .where(WorkflowRun.repository_id.in_(owned))
                .group_by(WorkflowRun.status)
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
        page: int,
        per_page: int,
    ):
        owned = self._owned_repositories(user_id)
        filters = [WorkflowRun.repository_id.in_(owned)]
        if status:
            filters.append(WorkflowRun.status == status)
        if repository_id:
            filters.append(WorkflowRun.repository_id == repository_id)
        if date_from:
            filters.append(WorkflowRun.created_at >= datetime.combine(date_from, time.min, tzinfo=timezone.utc))
        if date_to:
            filters.append(WorkflowRun.created_at <= datetime.combine(date_to, time.max, tzinfo=timezone.utc))

        total = await self.db.scalar(select(func.count(WorkflowRun.id)).where(*filters)) or 0
        rows = (await self.db.execute(
            select(WorkflowRun, Repository.full_name, Issue.number, Issue.title)
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .join(Issue, Issue.id == WorkflowRun.issue_id)
            .where(*filters)
            .order_by(WorkflowRun.created_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )).all()
        status_rows = (await self.db.execute(
            select(WorkflowRun.status, func.count(WorkflowRun.id))
            .where(*filters)
            .group_by(WorkflowRun.status)
        )).all()
        terminal_tasks = list((await self.db.execute(
            select(WorkflowRun.status, WorkflowRun.tasks).where(
                *filters,
                WorkflowRun.status.in_(("completed", "failed", "cancelled")),
            )
        )).all())
        return rows, total, dict(status_rows), terminal_tasks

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
