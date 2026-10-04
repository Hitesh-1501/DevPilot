from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.github_account import GitHubAccount
from app.models.project_configuration import ProjectConfiguration
from app.models.repository import Repository


class ProjectConfigurationRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(
        self,
        configuration_id: uuid.UUID,
    ) -> ProjectConfiguration | None:
        result = await self.db.execute(
            select(ProjectConfiguration).where(
                ProjectConfiguration.id == configuration_id
            )
        )

        return result.scalar_one_or_none()

    async def get_by_repository_id(
        self,
        repository_id: uuid.UUID,
    ) -> ProjectConfiguration | None:
        result = await self.db.execute(
            select(ProjectConfiguration).where(
                ProjectConfiguration.repository_id == repository_id
            )
        )

        return result.scalar_one_or_none()

    async def exists_for_user(
        self,
        user_id: uuid.UUID,
    ) -> bool:
        """Whether this user has finished onboarding.

        Onboarding ends with saving a project configuration for the
        chosen repository, so "has at least one saved configuration
        for one of my repositories" is the server-side source of truth
        (the browser's own onboarding state can't be trusted - it is
        per-browser and survives logging in as a different account).
        """

        result = await self.db.execute(
            select(ProjectConfiguration.id)
            .join(
                Repository,
                Repository.id == ProjectConfiguration.repository_id,
            )
            .join(
                GitHubAccount,
                GitHubAccount.id == Repository.github_account_id,
            )
            .where(GitHubAccount.user_id == user_id)
            .limit(1)
        )

        return result.first() is not None

    async def create(
        self,
        configuration: ProjectConfiguration,
    ) -> ProjectConfiguration:
        self.db.add(configuration)

        await self.db.flush()
        await self.db.refresh(configuration)

        return configuration

    async def update(
        self,
        configuration: ProjectConfiguration,
    ) -> ProjectConfiguration:
        await self.db.flush()
        await self.db.refresh(configuration)

        return configuration

    async def delete(
        self,
        configuration: ProjectConfiguration,
    ) -> None:
        await self.db.delete(configuration)
        await self.db.flush()