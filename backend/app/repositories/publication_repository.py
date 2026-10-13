from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.publication import WorkflowDocumentationDraft, WorkflowPublication, WorkflowReviewDecision


class PublicationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_review(self, workflow_id: uuid.UUID, *, for_update: bool = False):
        query = select(WorkflowReviewDecision).where(WorkflowReviewDecision.workflow_id == workflow_id)
        if for_update:
            query = query.with_for_update()
        return (await self.db.execute(query)).scalar_one_or_none()

    async def get_draft(self, workflow_id: uuid.UUID, *, for_update: bool = False):
        query = select(WorkflowDocumentationDraft).where(WorkflowDocumentationDraft.workflow_id == workflow_id)
        if for_update:
            query = query.with_for_update()
        return (await self.db.execute(query)).scalar_one_or_none()

    async def get_publication(self, workflow_id: uuid.UUID, *, for_update: bool = False):
        query = select(WorkflowPublication).where(WorkflowPublication.workflow_id == workflow_id)
        if for_update:
            query = query.with_for_update()
        return (await self.db.execute(query)).scalar_one_or_none()

    async def flush(self) -> None:
        await self.db.flush()

