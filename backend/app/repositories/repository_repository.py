from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.repository import Repository


class _UnsetType:
    __slots__ = ()


_UNSET = _UnsetType()


class RepositoryRepository:
    """Database operations for Repository records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(
        self,
        repository_id: uuid.UUID,
    ) -> Repository | None:
        result = await self.db.execute(
            select(Repository).where(
                Repository.id == repository_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_github_id(
        self,
        github_account_id: uuid.UUID,
        github_id: int,
    ) -> Repository | None:
        result = await self.db.execute(
            select(Repository).where(
                Repository.github_account_id == github_account_id,
                Repository.github_id == github_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_full_name(
        self,
        github_account_id: uuid.UUID,
        full_name: str,
    ) -> Repository | None:
        result = await self.db.execute(
            select(Repository).where(
                Repository.github_account_id == github_account_id,
                Repository.full_name == full_name
            )
        )

        return result.scalar_one_or_none()

    async def list_by_github_account(
        self,
        github_account_id: uuid.UUID,
        *,
        search: str | None = None,
        visibility: str | None = None,
        language: str | None = None,
        page: int = 1,
        per_page: int = 100,
    ) -> tuple[list[Repository], int]:
        """List repositories for a GitHub account, with a total count.

        ``search`` matches literal text case-insensitively against the
        repository name, owner, or full ``owner/name`` identity.
        """

        filters: list[Any] = [
            Repository.github_account_id == github_account_id
        ]

        if search:
            escaped = (
                search.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            pattern = f"%{escaped}%"
            filters.append(
                or_(
                    Repository.name.ilike(pattern, escape="\\"),
                    Repository.full_name.ilike(pattern, escape="\\"),
                    Repository.owner.ilike(pattern, escape="\\"),
                )
            )

        if visibility:
            filters.append(
                func.lower(Repository.visibility) == visibility.lower()
            )

        if language:
            filters.append(
                func.lower(Repository.language) == language.lower()
            )

        count_result = await self.db.execute(
            select(func.count())
            .select_from(Repository)
            .where(*filters)
        )

        total_count = count_result.scalar_one()

        result = await self.db.execute(
            select(Repository)
            .where(*filters)
            .order_by(func.lower(Repository.name), Repository.id)
            .offset((page - 1) * per_page)
            .limit(per_page)
        )

        return list(result.scalars().all()), total_count

    async def create(
        self,
        github_account_id: uuid.UUID,
        github_id: int,
        name: str,
        full_name: str,
        owner: str,
        visibility: str,
        default_branch: str,
        html_url: str,
        description: str | None = None,
        language: str | None = None,
        github_updated_at: Any = None,
        availability_status: str = "available",
        last_access_verified_at: Any = None,
    ) -> Repository:
        repository = Repository(
            github_account_id=github_account_id,
            github_id=github_id,
            name=name,
            full_name=full_name,
            description=description,
            owner=owner,
            visibility=visibility,
            default_branch=default_branch,
            html_url=html_url,
            language=language,
            github_updated_at=github_updated_at,
            availability_status=availability_status,
            last_access_verified_at=last_access_verified_at,
        )

        self.db.add(repository)
        await self.db.flush()
        await self.db.refresh(repository)

        return repository

    async def update(
        self,
        repository: Repository,
        *,
        name: str | None = None,
        full_name: str | None = None,
        description: str | None | _UnsetType = _UNSET,
        owner: str | None = None,
        visibility: str | None = None,
        default_branch: str | None = None,
        html_url: str | None = None,
        language: str | None | _UnsetType = _UNSET,
        github_updated_at: Any = _UNSET,
        availability_status: str | None = None,
        last_access_verified_at: Any = None,
        unavailable_at: Any = None,
    ) -> Repository:
        if name is not None:
            repository.name = name

        if full_name is not None:
            repository.full_name = full_name

        if not isinstance(description, _UnsetType):
            repository.description = description

        if owner is not None:
            repository.owner = owner

        if visibility is not None:
            repository.visibility = visibility

        if default_branch is not None:
            repository.default_branch = default_branch

        if html_url is not None:
            repository.html_url = html_url

        if not isinstance(language, _UnsetType):
            repository.language = language

        if not isinstance(github_updated_at, _UnsetType):
            repository.github_updated_at = github_updated_at

        if availability_status is not None:
            repository.availability_status = availability_status
            repository.unavailable_at = unavailable_at

        if last_access_verified_at is not None:
            repository.last_access_verified_at = last_access_verified_at

        await self.db.flush()
        await self.db.refresh(repository)

        return repository

    async def mark_unseen_unavailable(
        self, github_account_id: uuid.UUID, seen_github_ids: set[int], *, unavailable_at: datetime
    ) -> int:
        repositories, _ = await self.list_by_github_account(github_account_id, page=1, per_page=100000)
        changed = 0
        for repository in repositories:
            if repository.github_id not in seen_github_ids and repository.availability_status == "available":
                repository.availability_status = "unavailable"
                repository.unavailable_at = unavailable_at
                changed += 1
        await self.db.flush()
        return changed

    async def delete(
        self,
        repository: Repository,
    ) -> None:
        await self.db.delete(repository)
        await self.db.flush()
