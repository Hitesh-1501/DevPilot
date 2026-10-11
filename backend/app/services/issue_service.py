from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.issue import Issue
from app.repositories.issue_repository import IssueRepository


class IssueService:
    """Read-facing operations over DevPilot's locally synced issues."""

    def __init__(self, db: AsyncSession) -> None:
        self.repository = IssueRepository(db)

    async def get_by_id(
        self,
        issue_id: uuid.UUID,
    ) -> Issue | None:
        return await self.repository.get_by_id(issue_id)

    async def get_by_repository_and_number(
        self,
        repository_id: uuid.UUID,
        number: int,
    ) -> Issue | None:
        return await self.repository.get_by_repository_and_number(
            repository_id,
            number,
        )

    async def list_repository_issues(
        self,
        repository_id: uuid.UUID,
        *,
        state: str = "open",
        search: str | None = None,
        priority: str | None = None,
        page: int = 1,
        per_page: int = 30,
    ) -> tuple[list[Issue], int]:
        """Return a page of synced issues plus the total matching count."""

        return await self.repository.list_by_repository(
            repository_id,
            state=state,
            search=search,
            priority=priority,
            page=page,
            per_page=per_page,
        )

    async def list_account_issues(
        self,
        github_account_id: uuid.UUID,
        *,
        state: str = "open",
        search: str | None = None,
        priority: str | None = None,
        page: int = 1,
        per_page: int = 30,
    ) -> tuple[list[Issue], int]:
        return await self.repository.list_by_github_account(
            github_account_id,
            state=state,
            search=search,
            priority=priority,
            page=page,
            per_page=per_page,
        )
