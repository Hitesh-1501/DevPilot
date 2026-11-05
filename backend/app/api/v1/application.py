from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import CurrentUser, get_db
from app.core.exceptions import AppException
from app.schemas.application import (
    DashboardResponse,
    NotificationListResponse,
    NotificationResponse,
    ProfileAnalyticsResponse,
    ReportListResponse,
    SettingsResponse,
)
from app.schemas.auth import MessageResponse
from app.schemas.reporting import (
    KnowledgeItemResponse,
    KnowledgeSearchResponse,
    WorkflowReportArtifactResponse,
)
from app.services.application_service import ApplicationService
from app.services.notification_service import NotificationService
from app.services.profile_analytics_service import ProfileAnalyticsService
from app.services.reporting_service import ReportingService

router = APIRouter(tags=["Application"])


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    return await ApplicationService(db).dashboard(current_user.id)


@router.get("/profile/analytics", response_model=ProfileAnalyticsResponse)
async def get_profile_analytics(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    refresh: bool = Query(default=False),
):
    """Return cached, read-only GitHub analytics for the authenticated user."""

    response = await ProfileAnalyticsService(db).get(
        current_user.id, force_refresh=refresh
    )
    await db.commit()
    return response


@router.get("/reports", response_model=ReportListResponse)
async def list_reports(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    status: str | None = Query(default=None, pattern="^(pending|running|ready_for_execution|coding_complete|validation_failed|awaiting_publication|failed|completed|cancelled)$"),
    repository_id: uuid.UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = Query(default=None, max_length=120),
    sort_by: str = Query(default="started", pattern="^(started|updated|status|issue)$"),
    sort_direction: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
):
    if date_from and date_to and date_from > date_to:
        raise AppException(
            "date_from must be on or before date_to.", status_code=400, code="REPORT_DATE_RANGE_INVALID"
        )
    return await ApplicationService(db).reports(
        current_user.id, status=status, repository_id=repository_id,
        date_from=date_from, date_to=date_to, search=search,
        sort_by=sort_by, sort_direction=sort_direction, page=page, per_page=per_page,
    )


@router.post("/reports/{run_id}/artifact", response_model=WorkflowReportArtifactResponse)
async def generate_report_artifact(
    run_id: uuid.UUID, current_user: CurrentUser, db: AsyncSession = Depends(get_db),
):
    artifact = await ReportingService(db).generate(current_user.id, run_id)
    await db.commit()
    return artifact


@router.get("/reports/{run_id}/artifact", response_model=WorkflowReportArtifactResponse)
async def get_report_artifact(
    run_id: uuid.UUID, current_user: CurrentUser, db: AsyncSession = Depends(get_db),
):
    return await ReportingService(db).latest(current_user.id, run_id)


@router.post("/reports/{run_id}/knowledge", response_model=KnowledgeItemResponse)
async def ingest_report_knowledge(
    run_id: uuid.UUID, current_user: CurrentUser, db: AsyncSession = Depends(get_db),
):
    item = await ReportingService(db).ingest_public_knowledge(current_user.id, run_id)
    await db.commit()
    return item


@router.get("/knowledge", response_model=KnowledgeSearchResponse)
async def search_solution_knowledge(
    current_user: CurrentUser,
    repository_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    query: str = Query(default="", max_length=200),
    limit: int = Query(default=5, ge=1, le=10),
):
    items = await ReportingService(db).search(current_user.id, repository_id, query, limit)
    return KnowledgeSearchResponse(items=items, limit=limit)


@router.get("/notifications", response_model=NotificationListResponse)
async def list_notifications(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    unread_only: bool = False,
    category: Literal["workflow", "plan", "publication"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
):
    if date_from and date_to and date_from > date_to:
        raise AppException(
            "date_from must be on or before date_to.", status_code=400,
            code="NOTIFICATION_DATE_RANGE_INVALID",
        )
    return await NotificationService(db).list(
        current_user.id, unread_only=unread_only, category=category,
        date_from=date_from, date_to=date_to, page=page, per_page=per_page,
    )


@router.post("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    item = await NotificationService(db).mark_read(current_user.id, notification_id)
    await db.commit()
    return item


@router.post("/notifications/read-all", response_model=MessageResponse)
async def mark_all_notifications_read(
    current_user: CurrentUser, db: AsyncSession = Depends(get_db)
):
    await NotificationService(db).mark_all_read(current_user.id)
    await db.commit()
    return MessageResponse(message="Notifications marked as read.")


@router.get("/settings", response_model=SettingsResponse)
async def get_settings(current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    return await ApplicationService(db).settings(current_user.id)
