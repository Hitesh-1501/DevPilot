from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project_configuration import ProjectConfiguration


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