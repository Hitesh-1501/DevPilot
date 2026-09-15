from __future__ import annotations

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.issue import Issue
from app.repositories.issue_repository import IssueRepository


class IssueSyncService:
    """Synchronize GitHub issues with DevPilot issues."""

    def __init__(self, db: AsyncSession) -> None:
        self.issue_repository = IssueRepository(db)

    @staticmethod
    def _parse_datetime(value: str | None) -> datetime | None:
        if not value:
            return None

        # GitHub returns ISO-8601 timestamps like "2024-01-01T00:00:00Z".
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    @staticmethod
    def _extract_labels(github_issue: dict[str, Any]) -> list[str]:
        labels = github_issue.get("labels") or []

        names: list[str] = []

        for label in labels:
            # GitHub usually returns label objects, but the issue
            # search endpoint can return plain label names too.
            if isinstance(label, dict):
                name = label.get("name")
                if name:
                    names.append(name)
            elif isinstance(label, str):
                names.append(label)

        return names

    @staticmethod
    def _extract_assignee_login(
        github_issue: dict[str, Any],
    ) -> str | None:
        assignee = github_issue.get("assignee")

        if isinstance(assignee, dict):
            return assignee.get("login")

        assignees = github_issue.get("assignees") or []

        if assignees and isinstance(assignees[0], dict):
            return assignees[0].get("login")

        return None

    async def sync_issue(
        self,
        repository_id: uuid.UUID,
        github_issue: dict[str, Any],
    ) -> Issue:
        """Create or update the local Issue record for a GitHub issue."""

        github_id = github_issue["id"]

        existing_issue = await self.issue_repository.get_by_github_id(
            github_id
        )

        author = github_issue.get("user") or {}

        fields: dict[str, Any] = {
            "title": github_issue["title"],
            "body": github_issue.get("body"),
            "state": github_issue["state"],
            "html_url": github_issue["html_url"],
            "labels": self._extract_labels(github_issue),
            "author_login": author.get("login"),
            "assignee_login": self._extract_assignee_login(
                github_issue
            ),
            "comments_count": github_issue.get("comments", 0),
            "github_created_at": self._parse_datetime(
                github_issue.get("created_at")
            ),
            "github_updated_at": self._parse_datetime(
                github_issue.get("updated_at")
            ),
            "closed_at": self._parse_datetime(
                github_issue.get("closed_at")
            ),
        }

        if existing_issue is not None:
            return await self.issue_repository.update(
                existing_issue,
                **fields,
            )

        return await self.issue_repository.create(
            repository_id=repository_id,
            github_id=github_id,
            number=github_issue["number"],
            **fields,
        )

    async def sync_issues(
        self,
        repository_id: uuid.UUID,
        github_issues: list[dict[str, Any]],
    ) -> list[Issue]:
        """Sync a batch of GitHub issues, in the order given."""

        synced: list[Issue] = []

        for github_issue in github_issues:
            synced.append(
                await self.sync_issue(repository_id, github_issue)
            )

        return synced
