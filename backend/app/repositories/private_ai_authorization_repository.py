from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.private_ai_authorization import PrivateAIDataAuthorization


class PrivateAIDataAuthorizationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        user_id: uuid.UUID,
        github_account_id: uuid.UUID,
        repository_id: uuid.UUID,
        repository_visibility: str,
        provider_identifier: str,
        data_categories: list[str],
    ) -> PrivateAIDataAuthorization:
        record = PrivateAIDataAuthorization(
            user_id=user_id,
            github_account_id=github_account_id,
            repository_id=repository_id,
            repository_visibility=repository_visibility,
            provider_identifier=provider_identifier,
            data_categories=sorted(set(data_categories)),
            authorization_action="accepted",
        )
        self.db.add(record)
        await self.db.flush()
        await self.db.refresh(record)
        return record

    async def get_bound(
        self,
        authorization_id: uuid.UUID,
        *,
        user_id: uuid.UUID,
        github_account_id: uuid.UUID,
        repository_id: uuid.UUID,
    ) -> PrivateAIDataAuthorization | None:
        result = await self.db.execute(
            select(PrivateAIDataAuthorization).where(
                PrivateAIDataAuthorization.id == authorization_id,
                PrivateAIDataAuthorization.user_id == user_id,
                PrivateAIDataAuthorization.github_account_id == github_account_id,
                PrivateAIDataAuthorization.repository_id == repository_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_latest_bound(
        self,
        *,
        user_id: uuid.UUID,
        github_account_id: uuid.UUID,
        repository_id: uuid.UUID,
        provider_identifier: str,
    ) -> PrivateAIDataAuthorization | None:
        result = await self.db.execute(
            select(PrivateAIDataAuthorization)
            .where(
                PrivateAIDataAuthorization.user_id == user_id,
                PrivateAIDataAuthorization.github_account_id == github_account_id,
                PrivateAIDataAuthorization.repository_id == repository_id,
                PrivateAIDataAuthorization.provider_identifier == provider_identifier,
            )
            .order_by(PrivateAIDataAuthorization.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
