from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.models.github_account import GitHubAccount
from app.models.publication import WorkflowDocumentationDraft, WorkflowReviewDecision
from app.models.reporting import SolutionKnowledge, WorkflowReportArtifact
from app.models.repository import Repository
from app.models.workflow import WorkflowRun


class ReportingRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def owned_run(self, user_id: uuid.UUID, run_id: uuid.UUID) -> WorkflowRun | None:
        result = await self.db.execute(
            select(WorkflowRun)
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .join(GitHubAccount, GitHubAccount.id == Repository.github_account_id)
            .where(WorkflowRun.id == run_id, GitHubAccount.user_id == user_id)
            .options(
                selectinload(WorkflowRun.issue), selectinload(WorkflowRun.repository),
                selectinload(WorkflowRun.publication), selectinload(WorkflowRun.events),
            )
        )
        return result.scalar_one_or_none()

    async def latest_report(self, workflow_id: uuid.UUID) -> WorkflowReportArtifact | None:
        return (await self.db.execute(
            select(WorkflowReportArtifact).where(WorkflowReportArtifact.workflow_id == workflow_id)
            .order_by(WorkflowReportArtifact.version.desc()).limit(1)
        )).scalar_one_or_none()

    async def report_by_digest(self, workflow_id: uuid.UUID, digest: str) -> WorkflowReportArtifact | None:
        return (await self.db.execute(select(WorkflowReportArtifact).where(
            WorkflowReportArtifact.workflow_id == workflow_id,
            WorkflowReportArtifact.evidence_digest == digest,
        ))).scalar_one_or_none()

    async def create_report(self, **values) -> WorkflowReportArtifact:
        row = WorkflowReportArtifact(**values)
        try:
            async with self.db.begin_nested():
                self.db.add(row)
                await self.db.flush()
            return row
        except IntegrityError:
            existing = await self.report_by_digest(values["workflow_id"], values["evidence_digest"])
            if existing is None:
                raise
            return existing

    async def review_decision(self, workflow_id: uuid.UUID) -> WorkflowReviewDecision | None:
        return (await self.db.execute(select(WorkflowReviewDecision).where(
            WorkflowReviewDecision.workflow_id == workflow_id,
        ))).scalar_one_or_none()

    async def documentation_draft(self, workflow_id: uuid.UUID) -> WorkflowDocumentationDraft | None:
        return (await self.db.execute(select(WorkflowDocumentationDraft).where(
            WorkflowDocumentationDraft.workflow_id == workflow_id,
        ))).scalar_one_or_none()

    async def knowledge_for_report(self, report_id: uuid.UUID) -> SolutionKnowledge | None:
        return (await self.db.execute(select(SolutionKnowledge).where(
            SolutionKnowledge.report_artifact_id == report_id
        ))).scalar_one_or_none()

    async def create_knowledge(self, **values) -> SolutionKnowledge:
        row = SolutionKnowledge(**values)
        try:
            async with self.db.begin_nested():
                self.db.add(row)
                await self.db.flush()
            return row
        except IntegrityError:
            existing = await self.knowledge_for_report(values["report_artifact_id"])
            if existing is None:
                raise
            return existing

    async def search_knowledge(self, *, user_id: uuid.UUID, repository_id: uuid.UUID, query: str, limit: int) -> list[SolutionKnowledge]:
        terms = [term for term in query.lower().split() if len(term) >= 2][:8]
        filters = [
            SolutionKnowledge.repository_id == repository_id,
            GitHubAccount.user_id == user_id,
            Repository.availability_status == "available",
            func.lower(Repository.visibility) == "public",
        ]
        if terms:
            filters.append(or_(*[
                func.lower(SolutionKnowledge.title + " " + SolutionKnowledge.summary).contains(
                    term, autoescape=True
                )
                for term in terms
            ]))
        result = await self.db.execute(
            select(SolutionKnowledge)
            .join(Repository, Repository.id == SolutionKnowledge.repository_id)
            .join(GitHubAccount, GitHubAccount.id == Repository.github_account_id)
            .where(*filters).order_by(SolutionKnowledge.created_at.desc()).limit(limit)
        )
        return list(result.scalars())
