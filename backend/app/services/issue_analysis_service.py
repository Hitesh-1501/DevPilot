from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from ai.agents.issue_analyzer.main import IssueAnalyzerAgent
from ai.context.issue_context import (
    IssueComment,
    build_issue_analysis_context,
    build_reusable_knowledge_excerpts,
)
from ai.llm.base import LLMClient, LLMGenerationError
from app.models.issue import Issue
from app.models.issue_analysis import AnalysisStatus, IssueAnalysis
from app.models.repository import Repository
from app.repositories.issue_analysis_repository import IssueAnalysisRepository
from app.services.llm_client_factory import get_llm_client
from app.repositories.issue_generation_lock import lock_issue


class IssueAnalysisService:
    """The "AI Analysis Service" from the Day 17 flow diagram.

    This is the seam between the backend and the `ai/` engine:
    everything on this side of the line is FastAPI/SQLAlchemy/business
    logic; everything on the other side (``IssueAnalyzerAgent`` and
    below) is provider-agnostic AI code with no knowledge of HTTP,
    the database, or GitHub. This service's job is exactly the three
    steps in the middle of the flow diagram:

        Backend Issue Service → [this] → AI Model → PostgreSQL

    i.e. turn a DB `Issue` + `Repository` (already fetched by the
    caller) into agent input, run the agent, and persist whatever it
    returns — success or failure — as a new `IssueAnalysis` row.
    """

    def __init__(
        self,
        db: AsyncSession,
        *,
        llm_client: LLMClient | None = None,
    ) -> None:
        self._repository = IssueAnalysisRepository(db)
        # Stored, not resolved yet — get_latest_analysis/list_analyses
        # never touch an LLM client at all, so building one (which
        # means constructing a real Gemini client when configured)
        # only happens lazily, in analyze_issue, when it's actually
        # needed. Explicit injection (always used by tests) still wins
        # over the factory default either way.
        self._explicit_llm_client = llm_client
        self._agent: IssueAnalyzerAgent | None = None

    def _get_agent(self) -> IssueAnalyzerAgent:
        if self._agent is None:
            self._agent = IssueAnalyzerAgent(
                llm_client=self._explicit_llm_client or get_llm_client()
            )

        return self._agent

    async def analyze_issue(
        self,
        repository: Repository,
        issue: Issue,
        *,
        comments: list[IssueComment] | None = None,
        source_branch: str | None = None,
        source_revision: str | None = None,
        private_ai_authorization_id: uuid.UUID | None = None,
        reusable_knowledge: list[dict] | None = None,
    ) -> IssueAnalysis:
        """Run a new analysis for ``issue`` and persist the outcome.

        Always creates a new row (see `IssueAnalysis`'s docstring on
        why this is append-only). On success the row is marked
        completed with the agent's structured result; on any
        ``LLMGenerationError`` it's marked failed with the error
        message instead of raising — a failed analysis is a normal,
        recordable outcome, not an exception for the caller to handle.
        """

        if issue.repository_id != repository.id:
            raise ValueError("Issue does not belong to this repository.")
        await lock_issue(self._repository.db, issue.id)
        analysis = await self._repository.create(
            issue_id=issue.id,
            status=AnalysisStatus.IN_PROGRESS,
            model_used="unavailable",
            source_branch=source_branch,
            source_revision=source_revision,
            private_ai_authorization_id=private_ai_authorization_id,
            reusable_knowledge=reusable_knowledge,
        )

        context = build_issue_analysis_context(
            repository_owner=repository.owner,
            repository_name=repository.name,
            repository_full_name=repository.full_name,
            repository_description=repository.description,
            repository_language=repository.language,
            repository_default_branch=source_branch or repository.default_branch,
            issue_number=issue.number,
            issue_title=issue.title,
            issue_body=issue.body,
            issue_state=issue.state,
            issue_labels=issue.labels,
            issue_author_login=issue.author_login,
            comments=comments,
            reusable_knowledge=build_reusable_knowledge_excerpts(reusable_knowledge),
        )

        try:
            analysis.model_used = self._get_agent().model_name
            result = await self._get_agent().analyze(context)
        except LLMGenerationError as error:
            return await self._repository.mark_failed(
                analysis,
                error_message=str(error),
            )
        except Exception:
            return await self._repository.mark_failed(analysis, error_message="AI provider unavailable. Please retry.")

        return await self._repository.mark_completed(
            analysis,
            problem_summary=result.problem_summary,
            possible_cause=result.possible_cause,
            severity=result.severity.value,
            affected_areas=result.affected_areas,
            recommendations=result.recommendations,
            confidence=result.confidence,
        )

    async def get_latest_analysis(
        self,
        issue_id: uuid.UUID,
    ) -> IssueAnalysis | None:
        return await self._repository.get_latest_by_issue_id(issue_id)

    async def get_by_id(
        self,
        analysis_id: uuid.UUID,
    ) -> IssueAnalysis | None:
        return await self._repository.get_by_id(analysis_id)

    async def list_analyses(
        self,
        issue_id: uuid.UUID,
    ) -> list[IssueAnalysis]:
        return await self._repository.list_by_issue_id(issue_id)
