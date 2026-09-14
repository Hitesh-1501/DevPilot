from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from ai.agents.engineering_planner.main import EngineeringPlannerAgent
from ai.agents.engineering_planner.validation import (
    EngineeringPlanValidationError,
)
from ai.context.engineering_plan_context import build_engineering_plan_context
from ai.context.issue_context import RepositoryContext
from ai.llm.base import LLMClient, LLMGenerationError
from app.models.engineering_plan import (
    EngineeringPlan,
    EngineeringPlanStatus,
    PlanApprovalStatus,
)
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.repository import Repository
from app.repositories.engineering_plan_repository import (
    EngineeringPlanRepository,
)
from app.services.llm_client_factory import get_llm_client


class EngineeringPlanApprovalError(Exception):
    """Raised when an approve/reject request doesn't apply.

    E.g. the plan hasn't finished generating, or has already been
    decided. The API layer maps this to a 400 with a specific code —
    it's a normal, expected outcome of a stale UI or a double-click,
    not a server error.
    """


class EngineeringPlanService:
    """The "Engineering Plan Generator" from the Day 19 flow diagram.

    Same shape as ``IssueAnalysisService`` (Day 17/18) on purpose: this
    is the seam between the backend and the `ai/` engine for the plan
    stage specifically. Takes an already-fetched ``Repository``,
    ``Issue``, and — the Day 19-specific input — a *completed*
    ``IssueAnalysis`` (the caller is responsible for choosing which
    one, typically the latest), builds agent input from it, runs the
    agent (which generates *and* validates), and persists success or
    failure as a new ``EngineeringPlan`` row.
    """

    def __init__(
        self,
        db: AsyncSession,
        *,
        llm_client: LLMClient | None = None,
    ) -> None:
        self._repository = EngineeringPlanRepository(db)
        # Lazy, same reasoning as IssueAnalysisService: get_latest_plan/
        # list_plans never need an LLM client, so one (a real Gemini
        # client, when configured) is only ever constructed inside
        # generate_plan, when it's actually needed.
        self._explicit_llm_client = llm_client
        self._agent: EngineeringPlannerAgent | None = None

    def _get_agent(self) -> EngineeringPlannerAgent:
        if self._agent is None:
            self._agent = EngineeringPlannerAgent(
                llm_client=self._explicit_llm_client or get_llm_client()
            )

        return self._agent

    async def generate_plan(
        self,
        repository: Repository,
        issue: Issue,
        analysis: IssueAnalysis,
    ) -> EngineeringPlan:
        """Run a new plan generation and persist the outcome.

        Always creates a new row (append-only — see
        ``EngineeringPlan``'s docstring). On success the row is marked
        completed with the agent's structured, validated result; on
        either ``LLMGenerationError`` (the model call failed) or
        ``EngineeringPlanValidationError`` (the model's plan doesn't
        hold together) it's marked failed with the error message
        instead of raising — same "a failed run is a normal, recorded
        outcome" reasoning as ``IssueAnalysisService``.
        """

        plan = await self._repository.create(
            issue_id=issue.id,
            analysis_id=analysis.id,
            status=EngineeringPlanStatus.IN_PROGRESS,
            model_used=self._get_agent().model_name,
        )

        context = build_engineering_plan_context(
            repository=RepositoryContext(
                owner=repository.owner,
                name=repository.name,
                full_name=repository.full_name,
                description=repository.description,
                language=repository.language,
                default_branch=repository.default_branch,
            ),
            issue_number=issue.number,
            issue_title=issue.title,
            analysis_problem_summary=analysis.problem_summary or "",
            analysis_possible_cause=analysis.possible_cause or "",
            analysis_severity=analysis.severity or "unknown",
            analysis_affected_areas=analysis.affected_areas,
            analysis_recommendations=analysis.recommendations,
        )

        try:
            result = await self._get_agent().generate(context)
        except (LLMGenerationError, EngineeringPlanValidationError) as error:
            return await self._repository.mark_failed(
                plan,
                error_message=str(error),
            )

        return await self._repository.mark_completed(
            plan,
            summary=result.summary,
            approach=result.approach,
            tasks=[task.model_dump(mode="json") for task in result.tasks],
            testing_strategy=result.testing_strategy,
        )

    async def get_latest_plan(
        self,
        issue_id: uuid.UUID,
    ) -> EngineeringPlan | None:
        return await self._repository.get_latest_by_issue_id(issue_id)

    async def list_plans(
        self,
        issue_id: uuid.UUID,
    ) -> list[EngineeringPlan]:
        return await self._repository.list_by_issue_id(issue_id)

    async def get_by_id(
        self,
        plan_id: uuid.UUID,
    ) -> EngineeringPlan | None:
        return await self._repository.get_by_id(plan_id)

    async def approve_plan(
        self,
        plan: EngineeringPlan,
    ) -> EngineeringPlan:
        """Mark a plan approved — the checkpoint that would hand it
        off to an execution stage (not built yet; see EngineeringPlan's
        docstring). Only valid for a completed plan still awaiting a
        decision.
        """

        self._require_decidable(plan)

        return await self._repository.update_approval_status(
            plan,
            PlanApprovalStatus.APPROVED,
        )

    async def reject_plan(
        self,
        plan: EngineeringPlan,
    ) -> EngineeringPlan:
        """Mark a plan rejected. Rejecting never deletes or modifies
        the plan's content, the analysis it came from, or the issue —
        it only records the decision. The issue and its analysis
        remain exactly as they were, so the user can review and
        regenerate from the same starting point.
        """

        self._require_decidable(plan)

        return await self._repository.update_approval_status(
            plan,
            PlanApprovalStatus.REJECTED,
        )

    @staticmethod
    def _require_decidable(plan: EngineeringPlan) -> None:
        if plan.status != EngineeringPlanStatus.COMPLETED.value:
            raise EngineeringPlanApprovalError(
                "Only a completed plan can be approved or rejected."
            )

        if plan.approval_status != PlanApprovalStatus.AWAITING_APPROVAL.value:
            raise EngineeringPlanApprovalError(
                "This plan has already been "
                f"{plan.approval_status.replace('_', ' ')}."
            )
