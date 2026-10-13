from __future__ import annotations

import math
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.repositories.notification_repository import NotificationRepository
from app.schemas.application import NotificationListResponse, NotificationResponse, Pagination


class NotificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.repository = NotificationRepository(db)

    async def emit(
        self,
        user_id: uuid.UUID,
        *,
        event_key: str,
        kind: str,
        title: str,
        message: str,
        resource_url: str | None,
    ) -> None:
        await self.repository.create_once(
            user_id=user_id, event_key=event_key, kind=kind, title=title,
            message=message, resource_url=resource_url,
        )

    async def list(self, user_id: uuid.UUID, *, unread_only: bool, page: int, per_page: int):
        items, total, unread = await self.repository.list_for_user(
            user_id, unread_only=unread_only, page=page, per_page=per_page
        )
        pages = math.ceil(total / per_page) if total else 0
        return NotificationListResponse(
            notifications=[NotificationResponse.model_validate(item) for item in items],
            unread_count=unread,
            pagination=Pagination(
                page=page, per_page=per_page, total_count=total, total_pages=pages,
                has_next=page < pages, has_previous=page > 1,
            ),
        )

    async def mark_read(self, user_id: uuid.UUID, notification_id: uuid.UUID):
        item = await self.repository.mark_read(user_id, notification_id)
        if item is None:
            raise AppException("Notification not found.", status_code=404, code="NOTIFICATION_NOT_FOUND")
        return NotificationResponse.model_validate(item)

    async def mark_all_read(self, user_id: uuid.UUID) -> None:
        await self.repository.mark_all_read(user_id)
