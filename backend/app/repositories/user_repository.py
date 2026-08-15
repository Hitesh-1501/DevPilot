from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """Database operations for User records."""


    @staticmethod
    async def create(
        db: AsyncSession,
        *,
        email: str,
        username: str,
        avatar_url: str | None = None,
    ) -> User:
        """Create a new User record."""
        user = User(
            email=email,
            username=username,
            avatar_url=avatar_url,
        )

        db.add(user)

        await db.flush()
        await db.refresh(user)

        return user

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> User | None:
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_username(
        db: AsyncSession,
        username: str,
    ) -> User | None:
        """Find a user by username."""

        result = await db.execute(
            select(User).where(User.username == username)
        )

        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_email(
        db: AsyncSession,
        email: str,
    ) -> User | None:
        result = await db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def update_last_login(
        db: AsyncSession,
        user: User,
        last_login: datetime,
    ) -> User:
        user.last_login = last_login

        await db.flush()
        await db.refresh(user)

        return user