from __future__ import annotations

import math
import uuid
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.repositories.notification_repository import NotificationRepository
from app.repositories.project_configuration_repository import ProjectConfigurationRepository
from app.schemas.application import NotificationListResponse, NotificationResponse, NotificationSummary, Pagination


NOTIFICATION_CATEGORIES: dict[str, set[str]] = {
    "workflow": {
        "workflow_failed", "workflow_completed", "workflow_post_change_failed",
        "workflow_post_change_completed", "coding_task_failed", "coding_task_completed",
    },
    "plan": {"plan_approved", "plan_rejected"},
    "publication": {"workflow_published"},
}
FAILURE_KINDS = {"workflow_failed", "workflow_post_change_failed", "coding_task_failed", "plan_rejected"}
APPROVAL_KINDS = {"plan_approved"}


class NotificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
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
        repository_id: uuid.UUID | None = None,
    ) -> None:
        if repository_id is not None:
            configuration = await ProjectConfigurationRepository(
                self.db
            ).get_by_repository_id(repository_id)
            if (
                configuration is not None
                and not configuration.workflow_notifications_enabled
            ):
                return

        await self.repository.create_once(
            user_id=user_id, event_key=event_key, kind=kind, title=title,
            message=message, resource_url=resource_url,
        )

    async def list(
        self, user_id: uuid.UUID, *, unread_only: bool, category: str | None,
        date_from: date | None, date_to: date | None, page: int, per_page: int,
    ):
        created_from = datetime.combine(date_from, time.min, timezone.utc) if date_from else None
        created_to = datetime.combine(date_to + timedelta(days=1), time.min, timezone.utc) if date_to else None
        items, total = await self.repository.list_for_user(
            user_id, unread_only=unread_only, kinds=NOTIFICATION_CATEGORIES.get(category or ""),
            created_from=created_from, created_to=created_to, page=page, per_page=per_page,
        )
        all_total, unread, kind_counts = await self.repository.summary_for_user(user_id)
        categories = {
            name: sum(kind_counts.get(kind, 0) for kind in kinds)
            for name, kinds in NOTIFICATION_CATEGORIES.items()
        }
        pages = math.ceil(total / per_page) if total else 0
        return NotificationListResponse(
            notifications=[NotificationResponse.model_validate(item) for item in items],
            unread_count=unread,
            summary=NotificationSummary(
                total=all_total,
                unread=unread,
                failures=sum(kind_counts.get(kind, 0) for kind in FAILURE_KINDS),
                approvals=sum(kind_counts.get(kind, 0) for kind in APPROVAL_KINDS),
                categories=categories,
            ),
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
