"""Serialize generation, review and workflow authorization for the same issue."""
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.issue import Issue
from app.core.exceptions import AppException


async def lock_issue(db: AsyncSession, issue_id) -> None:
    try:
        async with db.begin_nested():
            await db.execute(text("SET LOCAL lock_timeout = '5s'"))
            await db.execute(select(Issue.id).where(Issue.id == issue_id).with_for_update())
    except DBAPIError as error:
        if getattr(error.orig, "sqlstate", None) == "55P03":
            raise AppException(message="Another operation is running for this issue. Refresh and retry.",
                               status_code=409, code="ISSUE_GENERATION_BUSY") from error
        raise
