from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_session import UserSession


class UserSessionRepository:
    """Database operations for UserSession records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(
        self,
        session_id: uuid.UUID,
    ) -> UserSession | None:
        result = await self.db.execute(
            select(UserSession).where(
                UserSession.id == session_id
            )
        )
        return result.scalar_one_or_none()

    async def get_by_refresh_token(
        self,
        refresh_token: str,
    ) -> UserSession | None:
        result = await self.db.execute(
            select(UserSession).where(
                UserSession.refresh_token == refresh_token
            )
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: uuid.UUID,
        refresh_token: str,
        expires_at: datetime,
    ) -> UserSession:
        session = UserSession(
            user_id=user_id,
            refresh_token=refresh_token,
            expires_at=expires_at,
        )

        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)

        return session

    async def delete(
        self,
        session: UserSession,
    ) -> None:
        await self.db.delete(session)
        await self.db.flush()