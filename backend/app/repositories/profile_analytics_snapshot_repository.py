from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile_analytics_snapshot import ProfileAnalyticsSnapshot


class ProfileAnalyticsSnapshotRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(
        self, github_account_id: uuid.UUID, *, period_days: int, source: str
    ) -> ProfileAnalyticsSnapshot | None:
        result = await self.db.execute(
            select(ProfileAnalyticsSnapshot).where(
                ProfileAnalyticsSnapshot.github_account_id == github_account_id,
                ProfileAnalyticsSnapshot.period_days == period_days,
                ProfileAnalyticsSnapshot.source == source,
            )
        )
        return result.scalar_one_or_none()

    async def upsert(
        self,
        github_account_id: uuid.UUID,
        *,
        period_days: int,
        source: str,
        payload: dict,
        is_partial: bool,
        error_status: str | None,
        fetched_at: datetime,
        expires_at: datetime,
    ) -> None:
        statement = insert(ProfileAnalyticsSnapshot).values(
            github_account_id=github_account_id,
            period_days=period_days,
            source=source,
            payload=payload,
            is_partial=is_partial,
            error_status=error_status,
            fetched_at=fetched_at,
            expires_at=expires_at,
        )
        statement = statement.on_conflict_do_update(
            constraint="uq_profile_analytics_snapshot_scope",
            set_={
                "payload": statement.excluded.payload,
                "is_partial": statement.excluded.is_partial,
                "error_status": statement.excluded.error_status,
                "fetched_at": statement.excluded.fetched_at,
                "expires_at": statement.excluded.expires_at,
                "updated_at": func.clock_timestamp(),
            },
        )
        await self.db.execute(statement)

    async def mark_refresh_error(
        self,
        github_account_id: uuid.UUID,
        *,
        period_days: int,
        source: str,
        error_status: str,
        retry_at: datetime,
    ) -> None:
        await self.db.execute(
            update(ProfileAnalyticsSnapshot)
            .where(
                ProfileAnalyticsSnapshot.github_account_id == github_account_id,
                ProfileAnalyticsSnapshot.period_days == period_days,
                ProfileAnalyticsSnapshot.source == source,
            )
            .values(
                error_status=error_status,
                expires_at=retry_at,
                updated_at=func.clock_timestamp(),
            )
        )
