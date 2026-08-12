from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_session import UserSession


class UserSessionRepository:
    """Database operations for UserSession records."""
    
    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        session_id: uuid.UUID,
    ) -> UserSession | None:
        result = await db.execute(
            select(UserSession).where(UserSession.id == session_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_refresh_token(
        db: AsyncSession,
        refresh_token: str,
    ) -> UserSession | None:
        result = await db.execute(
            select(UserSession).where(
                UserSession.refresh_token == refresh_token
            )
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create(
        db: AsyncSession,
        user_id: uuid.UUID,
        refresh_token: str,
        expires_at,
    ) -> UserSession:
        session = UserSession(
            user_id=user_id,
            refresh_token=refresh_token,
            expires_at=expires_at,
        )

        db.add(session)
        await db.flush()
        await db.refresh(session)

        return session
    
    @staticmethod
    async def delete(
        db: AsyncSession,
        session: UserSession,
    ) -> None:
        await db.delete(session)
        await db.flush()