from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.issue import Issue
    from app.models.issue_analysis import IssueAnalysis


class EngineeringPlanStatus(str, Enum):
    """Lifecycle of one plan generation run. Same shape and same
    reasoning as ``AnalysisStatus`` in Day 17/18 — see that model."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class PlanApprovalStatus(str, Enum):
    """The human decision checkpoint between AI planning and AI
    execution (Week 3 design review, item 3/4/5): a generated plan is
    a recommendation, not an instruction — a developer decides whether
    DevPilot should act on it. Only meaningful once a plan's
    generation ``status`` is COMPLETED; a failed generation has
    nothing to approve or reject.
    """

    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


class EngineeringPlan(Base):
    """One AI-generated engineering plan for an issue.

    Append-only, same as ``IssueAnalysis``: regenerating a plan (e.g.
    against a newer analysis, or just to get a second opinion) creates
    a new row rather than overwriting the last one, so plan history is
    never lost — this is the "regeneration handling" Day 19 asks for.
    """

    __tablename__ = "engineering_plans"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    issue_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("issues.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Which analysis this plan was generated from. Stored alongside
    # issue_id (rather than requiring a join through it) since Day 19
    # explicitly asks for the plan to reference its source analysis,
    # and a caller asking "what was this plan based on" is a common
    # enough question to deserve a direct column.
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("issue_analyses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=EngineeringPlanStatus.PENDING.value,
    )

    # Only meaningful once status == COMPLETED. Defaults to
    # AWAITING_APPROVAL so every newly-generated plan starts as a
    # recommendation the developer hasn't acted on yet — not approved,
    # not rejected, until they explicitly choose one.
    approval_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=PlanApprovalStatus.AWAITING_APPROVAL.value,
        server_default=PlanApprovalStatus.AWAITING_APPROVAL.value,
    )

    model_used: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Copied from the completed analysis that produced this plan. These fields
    # are append-only execution evidence, not a view of current configuration.
    source_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_revision: Mapped[str | None] = mapped_column(String(64), nullable=True)

    summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    approach: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # list[dict] — each dict matches EngineeringTask's fields
    # (id, title, description, type, priority, dependencies,
    # estimated_complexity). Stored as JSONB rather than a normalized
    # tasks table: tasks only ever exist as part of one plan, are
    # never queried independently, and their shape is exactly the
    # agent's structured-output schema, so a join buys nothing here.
    tasks: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    testing_strategy: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    review_details: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    # Populated only when status == FAILED — either an LLMGenerationError
    # (the model call itself failed) or an EngineeringPlanValidationError
    # (the model returned a plan that doesn't hold together: duplicate
    # task ids, dependencies on unknown tasks, or a dependency cycle).
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # See IssueAnalysis.created_at for why clock_timestamp() and not
    # now(): now() is frozen at transaction start, which breaks
    # "most recent first" ordering for rows created in one transaction.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.clock_timestamp(),
        nullable=False,
    )

    issue: Mapped["Issue"] = relationship(
        "Issue",
        back_populates="engineering_plans",
    )

    analysis: Mapped["IssueAnalysis"] = relationship(
        "IssueAnalysis",
        back_populates="engineering_plans",
    )

    decisions: Mapped[list["EngineeringPlanDecision"]] = relationship(
        "EngineeringPlanDecision",
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="EngineeringPlanDecision.decided_at",
    )


class EngineeringPlanDecision(Base):
    """Immutable human approval/rejection evidence for one exact plan version."""

    __tablename__ = "engineering_plan_decisions"
    __table_args__ = (
        UniqueConstraint("plan_id", name="uq_engineering_plan_decision"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("engineering_plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    source_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_revision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False
    )

    plan: Mapped["EngineeringPlan"] = relationship("EngineeringPlan", back_populates="decisions")
