from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.engineering_plan import (
    EngineeringPlan,
    EngineeringPlanDecision,
    EngineeringPlanStatus,
    PlanApprovalStatus,
)
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.repository import Repository


class EngineeringPlanRepository:
    """Database operations for EngineeringPlan records.

    Mirrors ``IssueAnalysisRepository``'s shape exactly — same
    create/mark_completed/mark_failed/get_latest/list_by pattern.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(
        self,
        plan_id: uuid.UUID,
    ) -> EngineeringPlan | None:
        result = await self.db.execute(
            select(EngineeringPlan).where(
                EngineeringPlan.id == plan_id
            )
        )

        return result.scalar_one_or_none()

    async def get_latest_by_issue_id(
        self,
        issue_id: uuid.UUID,
    ) -> EngineeringPlan | None:
        result = await self.db.execute(
            select(EngineeringPlan)
            .where(EngineeringPlan.issue_id == issue_id)
            .order_by(EngineeringPlan.created_at.desc())
            .limit(1)
        )

        return result.scalar_one_or_none()

    async def get_latest_by_analysis_id(
        self,
        analysis_id: uuid.UUID,
    ) -> EngineeringPlan | None:
        result = await self.db.execute(
            select(EngineeringPlan)
            .where(EngineeringPlan.analysis_id == analysis_id)
            .order_by(EngineeringPlan.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def list_by_issue_id(
        self,
        issue_id: uuid.UUID,
    ) -> list[EngineeringPlan]:
        result = await self.db.execute(
            select(EngineeringPlan)
            .where(EngineeringPlan.issue_id == issue_id)
            .order_by(EngineeringPlan.created_at.desc())
        )

        return list(result.scalars().all())

    async def create(
        self,
        *,
        issue_id: uuid.UUID,
        analysis_id: uuid.UUID,
        status: EngineeringPlanStatus,
        model_used: str,
        source_branch: str | None = None,
        source_revision: str | None = None,
    ) -> EngineeringPlan:
        """Create a new (pending) plan generation run.

        Result fields aren't accepted here for the same reason as
        ``IssueAnalysisRepository.create`` — they're only known once
        generation (and validation) finishes, via ``mark_completed``.
        """

        plan = EngineeringPlan(
            issue_id=issue_id,
            analysis_id=analysis_id,
            status=status.value,
            model_used=model_used,
            source_branch=source_branch,
            source_revision=source_revision,
            tasks=[],
            testing_strategy=[],
        )

        self.db.add(plan)
        await self.db.flush()
        await self.db.refresh(plan)

        return plan

    async def mark_completed(
        self,
        plan: EngineeringPlan,
        *,
        summary: str,
        approach: str,
        tasks: list[dict[str, Any]],
        testing_strategy: list[str],
        review_details: dict[str, Any] | None = None,
    ) -> EngineeringPlan:
        plan.status = EngineeringPlanStatus.COMPLETED.value
        plan.summary = summary
        plan.approach = approach
        plan.tasks = tasks
        plan.testing_strategy = testing_strategy
        plan.review_details = review_details

        await self.db.flush()
        await self.db.refresh(plan)

        return plan

    async def mark_failed(
        self,
        plan: EngineeringPlan,
        *,
        error_message: str,
    ) -> EngineeringPlan:
        plan.status = EngineeringPlanStatus.FAILED.value
        plan.error_message = error_message

        await self.db.flush()
        await self.db.refresh(plan)

        return plan

    async def update_approval_status(
        self,
        plan: EngineeringPlan,
        approval_status: PlanApprovalStatus,
    ) -> EngineeringPlan:
        plan.approval_status = approval_status.value

        await self.db.flush()
        await self.db.refresh(plan)

        return plan

    async def get_decision(self, plan_id: uuid.UUID) -> EngineeringPlanDecision | None:
        result = await self.db.execute(
            select(EngineeringPlanDecision).where(EngineeringPlanDecision.plan_id == plan_id)
        )
        return result.scalar_one_or_none()

    async def create_decision(
        self,
        *,
        plan: EngineeringPlan,
        actor_user_id: uuid.UUID,
        decision: PlanApprovalStatus,
        plan_digest: str,
        rationale: str | None,
    ) -> EngineeringPlanDecision:
        row = EngineeringPlanDecision(
            plan_id=plan.id,
            actor_user_id=actor_user_id,
            decision=decision.value,
            rationale=rationale.strip() if rationale and rationale.strip() else None,
            plan_digest=plan_digest,
            source_branch=plan.source_branch,
            source_revision=plan.source_revision,
        )
        self.db.add(row)
        await self.db.flush()
        return row

    async def owner_user_id(self, issue_id: uuid.UUID) -> uuid.UUID | None:
        result = await self.db.execute(
            select(GitHubAccount.user_id)
            .join(Repository, Repository.github_account_id == GitHubAccount.id)
            .join(Issue, Issue.repository_id == Repository.id)
            .where(Issue.id == issue_id)
        )
        return result.scalar_one_or_none()
