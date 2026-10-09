from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.issue import Issue
from app.models.repository import Repository


def _priority_filter(priority: str):
    label_text = cast(Issue.labels, String)
    needles = {
        "critical": ("critical", "p0", "blocker"),
        "high": ("high", "p1"),
        "medium": ("medium", "p2"),
        "low": ("low", "p3"),
    }[priority]
    return or_(*(label_text.ilike(f"%{needle}%") for needle in needles))


class IssueRepository:
    """Database operations for Issue records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(
        self,
        issue_id: uuid.UUID,
    ) -> Issue | None:
        result = await self.db.execute(
            select(Issue).where(Issue.id == issue_id)
        )

        return result.scalar_one_or_none()

    async def get_by_github_id(
        self,
        github_id: int,
    ) -> Issue | None:
        result = await self.db.execute(
            select(Issue).where(Issue.github_id == github_id)
        )

        return result.scalar_one_or_none()

    async def get_by_repository_and_number(
        self,
        repository_id: uuid.UUID,
        number: int,
    ) -> Issue | None:
        result = await self.db.execute(
            select(Issue).where(
                Issue.repository_id == repository_id,
                Issue.number == number,
            )
        )

        return result.scalar_one_or_none()

    async def list_by_repository(
        self,
        repository_id: uuid.UUID,
        *,
        state: str = "open",
        search: str | None = None,
        priority: str | None = None,
        page: int = 1,
        per_page: int = 30,
    ) -> tuple[list[Issue], int]:
        """List issues stored for a repository, with a total count.

        ``state`` may be "open", "closed", or "all". ``search`` matches
        (case-insensitively) against the issue title.
        """

        filters: list[Any] = [Issue.repository_id == repository_id]

        if state != "all":
            filters.append(Issue.state == state)

        if search:
            filters.append(Issue.title.ilike(f"%{search}%"))

        if priority:
            filters.append(_priority_filter(priority))

        count_result = await self.db.execute(
            select(func.count())
            .select_from(Issue)
            .where(*filters)
        )

        total_count = count_result.scalar_one()

        result = await self.db.execute(
            select(Issue)
            .where(*filters)
            .order_by(Issue.number.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )

        return list(result.scalars().all()), total_count

    async def list_by_github_account(
        self,
        github_account_id: uuid.UUID,
        *,
        state: str = "open",
        search: str | None = None,
        priority: str | None = None,
        page: int = 1,
        per_page: int = 30,
    ) -> tuple[list[Issue], int]:
        filters: list[Any] = [
            Repository.github_account_id == github_account_id,
        ]
        if state != "all":
            filters.append(Issue.state == state)
        if search:
            filters.append(Issue.title.ilike(f"%{search}%"))
        if priority:
            filters.append(_priority_filter(priority))

        base = select(Issue).join(Repository).where(*filters)
        count_result = await self.db.execute(
            select(func.count()).select_from(Issue).join(Repository).where(*filters)
        )
        result = await self.db.execute(
            base.order_by(Issue.github_updated_at.desc().nullslast(), Issue.number.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        return list(result.scalars().all()), count_result.scalar_one()

    async def create(
        self,
        *,
        repository_id: uuid.UUID,
        github_id: int,
        number: int,
        title: str,
        state: str,
        html_url: str,
        body: str | None = None,
        labels: list[str] | None = None,
        author_login: str | None = None,
        assignee_login: str | None = None,
        comments_count: int = 0,
        github_created_at: Any = None,
        github_updated_at: Any = None,
        closed_at: Any = None,
    ) -> Issue:
        issue = Issue(
            repository_id=repository_id,
            github_id=github_id,
            number=number,
            title=title,
            body=body,
            state=state,
            html_url=html_url,
            labels=labels or [],
            author_login=author_login,
            assignee_login=assignee_login,
            comments_count=comments_count,
            github_created_at=github_created_at,
            github_updated_at=github_updated_at,
            closed_at=closed_at,
        )

        self.db.add(issue)
        await self.db.flush()
        await self.db.refresh(issue)

        return issue

    async def update(
        self,
        issue: Issue,
        *,
        title: str | None = None,
        body: str | None = None,
        state: str | None = None,
        html_url: str | None = None,
        labels: list[str] | None = None,
        author_login: str | None = None,
        assignee_login: str | None = None,
        comments_count: int | None = None,
        github_created_at: Any = None,
        github_updated_at: Any = None,
        closed_at: Any = None,
    ) -> Issue:
        if title is not None:
            issue.title = title

        if body is not None:
            issue.body = body

        if state is not None:
            issue.state = state

        if html_url is not None:
            issue.html_url = html_url

        if labels is not None:
            issue.labels = labels

        if author_login is not None:
            issue.author_login = author_login

        # assignee_login is intentionally allowed to be cleared (an
        # issue can be unassigned), so it is not None-guarded here —
        # callers pass the current GitHub value explicitly.
        issue.assignee_login = assignee_login

        if comments_count is not None:
            issue.comments_count = comments_count

        if github_created_at is not None:
            issue.github_created_at = github_created_at

        if github_updated_at is not None:
            issue.github_updated_at = github_updated_at

        # closed_at is also allowed to be cleared (a closed issue can
        # be reopened on GitHub), so it is set unconditionally.
        issue.closed_at = closed_at

        await self.db.flush()
        await self.db.refresh(issue)

        return issue

    async def delete(
        self,
        issue: Issue,
    ) -> None:
        await self.db.delete(issue)
        await self.db.flush()
