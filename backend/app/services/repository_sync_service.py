from __future__ import annotations

from datetime import datetime
from datetime import timezone
from typing import Any
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.repository import Repository
from app.repositories.repository_repository import RepositoryRepository


class RepositorySyncService:
    """Synchronize GitHub repositories with DevPilot repositories."""

    def __init__(self, db: AsyncSession) -> None:
        self.repository_repository = RepositoryRepository(db)

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if not isinstance(value, str) or not value.strip():
            return None
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    async def sync_repository(
        self,
        github_account_id: uuid.UUID,
        github_repository: dict[str, Any],
    ) -> Repository:
        github_id = github_repository["id"]

        existing_repository = (
            await self.repository_repository.get_by_github_id(
                github_account_id,
                github_id
            )
        )

        owner = github_repository["owner"]["login"]

        visibility = (
            "private"
            if github_repository.get("private", False)
            else "public"
        )

        if existing_repository is not None:
            return await self.repository_repository.update(
                existing_repository,
                name=github_repository["name"],
                full_name=github_repository["full_name"],
                description=github_repository.get("description"),
                owner=owner,
                visibility=visibility,
                default_branch=github_repository["default_branch"],
                html_url=github_repository["html_url"],
                language=github_repository.get("language"),
                github_updated_at=self._parse_datetime(
                    github_repository.get("updated_at")
                ),
                availability_status="available",
                last_access_verified_at=datetime.now(timezone.utc),
                unavailable_at=None,
            )

        return await self.repository_repository.create(
            github_account_id=github_account_id,
            github_id=github_id,
            name=github_repository["name"],
            full_name=github_repository["full_name"],
            description=github_repository.get("description"),
            owner=owner,
            visibility=visibility,
            default_branch=github_repository["default_branch"],
            html_url=github_repository["html_url"],
            language=github_repository.get("language"),
            github_updated_at=self._parse_datetime(
                github_repository.get("updated_at")
            ),
            availability_status="available",
            last_access_verified_at=datetime.now(timezone.utc),
        )

    async def reconcile_complete_sync(
        self, github_account_id: uuid.UUID, seen_github_ids: set[int]
    ) -> int:
        return await self.repository_repository.mark_unseen_unavailable(
            github_account_id, seen_github_ids, unavailable_at=datetime.now(timezone.utc)
        )
