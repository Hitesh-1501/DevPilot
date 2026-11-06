from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.issue_analysis import AnalysisStatus, IssueAnalysis


class IssueAnalysisRepository:
    """Database operations for IssueAnalysis records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(
        self,
        analysis_id: uuid.UUID,
    ) -> IssueAnalysis | None:
        result = await self.db.execute(
            select(IssueAnalysis).where(
                IssueAnalysis.id == analysis_id
            )
        )

        return result.scalar_one_or_none()

    async def get_latest_by_issue_id(
        self,
        issue_id: uuid.UUID,
    ) -> IssueAnalysis | None:
        result = await self.db.execute(
            select(IssueAnalysis)
            .where(IssueAnalysis.issue_id == issue_id)
            .order_by(IssueAnalysis.created_at.desc())
            .limit(1)
        )

        return result.scalar_one_or_none()

    async def list_by_issue_id(
        self,
        issue_id: uuid.UUID,
    ) -> list[IssueAnalysis]:
        result = await self.db.execute(
            select(IssueAnalysis)
            .where(IssueAnalysis.issue_id == issue_id)
            .order_by(IssueAnalysis.created_at.desc())
        )

        return list(result.scalars().all())

    async def create(
        self,
        *,
        issue_id: uuid.UUID,
        status: AnalysisStatus,
        model_used: str,
        source_branch: str | None = None,
        source_revision: str | None = None,
        private_ai_authorization_id: uuid.UUID | None = None,
        reusable_knowledge: list[dict] | None = None,
    ) -> IssueAnalysis:
        """Create a new (pending) analysis run.

        Fields describing the *result* are deliberately not accepted
        here — they're only known once the run finishes, and are set
        via ``mark_completed``/``mark_failed`` instead. This keeps a
        row from ever looking "completed" with fields half-filled-in.
        """

        analysis = IssueAnalysis(
            issue_id=issue_id,
            status=status.value,
            model_used=model_used,
            source_branch=source_branch,
            source_revision=source_revision,
            private_ai_authorization_id=private_ai_authorization_id,
            affected_areas=[],
            recommendations=[],
            reusable_knowledge=reusable_knowledge or [],
        )

        self.db.add(analysis)
        await self.db.flush()
        await self.db.refresh(analysis)

        return analysis

    async def mark_completed(
        self,
        analysis: IssueAnalysis,
        *,
        problem_summary: str,
        possible_cause: str,
        severity: str,
        affected_areas: list[str],
        recommendations: list[str],
        confidence: float,
    ) -> IssueAnalysis:
        analysis.status = AnalysisStatus.COMPLETED.value
        analysis.problem_summary = problem_summary
        analysis.possible_cause = possible_cause
        analysis.severity = severity
        analysis.affected_areas = affected_areas
        analysis.recommendations = recommendations
        analysis.confidence = confidence

        await self.db.flush()
        await self.db.refresh(analysis)

        return analysis

    async def mark_failed(
        self,
        analysis: IssueAnalysis,
        *,
        error_message: str,
    ) -> IssueAnalysis:
        analysis.status = AnalysisStatus.FAILED.value
        analysis.error_message = error_message

        await self.db.flush()
        await self.db.refresh(analysis)

        return analysis
