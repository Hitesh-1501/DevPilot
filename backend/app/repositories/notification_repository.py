from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification


class NotificationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_once(self, **values) -> None:
        await self.db.execute(
            insert(Notification).values(**values).on_conflict_do_nothing(
                constraint="uq_notification_user_event"
            )
        )

    async def list_for_user(
        self, user_id: uuid.UUID, *, unread_only: bool, kinds: set[str] | None,
        created_from: datetime | None, created_to: datetime | None,
        page: int, per_page: int,
    ):
        filters = [Notification.user_id == user_id]
        if unread_only:
            filters.append(Notification.is_read.is_(False))
        if kinds:
            filters.append(Notification.kind.in_(kinds))
        if created_from is not None:
            filters.append(Notification.created_at >= created_from)
        if created_to is not None:
            filters.append(Notification.created_at < created_to)
        total = await self.db.scalar(select(func.count(Notification.id)).where(*filters)) or 0
        items = list((await self.db.execute(
            select(Notification).where(*filters).order_by(Notification.created_at.desc())
            .offset((page - 1) * per_page).limit(per_page)
        )).scalars())
        return items, total

    async def summary_for_user(self, user_id: uuid.UUID) -> tuple[int, int, dict[str, int]]:
        total = await self.db.scalar(select(func.count(Notification.id)).where(
            Notification.user_id == user_id
        )) or 0
        unread = await self.db.scalar(select(func.count(Notification.id)).where(
            Notification.user_id == user_id, Notification.is_read.is_(False)
        )) or 0
        rows = (await self.db.execute(
            select(Notification.kind, func.count(Notification.id))
            .where(Notification.user_id == user_id)
            .group_by(Notification.kind)
        )).all()
        return total, unread, {kind: count for kind, count in rows}

    async def mark_read(self, user_id: uuid.UUID, notification_id: uuid.UUID) -> Notification | None:
        item = (await self.db.execute(select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user_id
        ))).scalar_one_or_none()
        if item is None:
            return None
        if not item.is_read:
            item.is_read = True
            item.read_at = datetime.now(timezone.utc)
            await self.db.flush()
            await self.db.refresh(item)
        return item

    async def mark_all_read(self, user_id: uuid.UUID) -> None:
        await self.db.execute(
            update(Notification).where(
                Notification.user_id == user_id, Notification.is_read.is_(False)
            ).values(is_read=True, read_at=datetime.now(timezone.utc))
        )
