from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project_configuration import ProjectConfiguration
from app.repositories.project_configuration_repository import (
    ProjectConfigurationRepository,
)


class ProjectConfigurationService:

    def __init__(self, db: AsyncSession):
        self.repository = ProjectConfigurationRepository(db)

    async def get_by_repository_id(
        self,
        repository_id: uuid.UUID,
    ) -> ProjectConfiguration | None:
        return await self.repository.get_by_repository_id(
            repository_id
        )

    async def create_configuration(
        self,
        repository_id: uuid.UUID,
        configured_branch: str,
        ai_analysis_enabled: bool,
        automatic_issue_analysis_enabled: bool,
        draft_pull_requests_enabled: bool,
        workflow_notifications_enabled: bool = True,
    ) -> ProjectConfiguration:

        configuration = ProjectConfiguration(
            repository_id=repository_id,
            configured_branch=configured_branch,
            ai_analysis_enabled=ai_analysis_enabled,
            automatic_issue_analysis_enabled=(
                automatic_issue_analysis_enabled
            ),
            draft_pull_requests_enabled=draft_pull_requests_enabled,
            workflow_notifications_enabled=workflow_notifications_enabled,
        )

        return await self.repository.create(configuration)

    async def update_configuration(
        self,
        configuration: ProjectConfiguration,
        configured_branch: str,
        ai_analysis_enabled: bool,
        automatic_issue_analysis_enabled: bool,
        draft_pull_requests_enabled: bool,
        workflow_notifications_enabled: bool = True,
    ) -> ProjectConfiguration:

        configuration.configured_branch = configured_branch
        configuration.ai_analysis_enabled = ai_analysis_enabled
        configuration.automatic_issue_analysis_enabled = (
            automatic_issue_analysis_enabled
        )
        configuration.draft_pull_requests_enabled = (
            draft_pull_requests_enabled
        )
        configuration.workflow_notifications_enabled = (
            workflow_notifications_enabled
        )

        return await self.repository.update(configuration)

    async def save_or_update_configuration(
        self,
        repository_id: uuid.UUID,
        configured_branch: str,
        ai_analysis_enabled: bool,
        automatic_issue_analysis_enabled: bool,
        draft_pull_requests_enabled: bool,
        workflow_notifications_enabled: bool = True,
    ) -> ProjectConfiguration:

        configuration = await self.get_by_repository_id(
            repository_id
        )

        if configuration is None:
            return await self.create_configuration(
                repository_id=repository_id,
                configured_branch=configured_branch,
                ai_analysis_enabled=ai_analysis_enabled,
                automatic_issue_analysis_enabled=(
                    automatic_issue_analysis_enabled
                ),
                draft_pull_requests_enabled=draft_pull_requests_enabled,
                workflow_notifications_enabled=(
                    workflow_notifications_enabled
                ),
            )

        return await self.update_configuration(
            configuration=configuration,
            configured_branch=configured_branch,
            ai_analysis_enabled=ai_analysis_enabled,
            automatic_issue_analysis_enabled=(
                automatic_issue_analysis_enabled
            ),
            draft_pull_requests_enabled=draft_pull_requests_enabled,
            workflow_notifications_enabled=(
                workflow_notifications_enabled
            ),
        )
