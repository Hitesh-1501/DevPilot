from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.issue import Issue
    from app.models.engineering_plan import EngineeringPlan


class AnalysisStatus(str, Enum):
    """Lifecycle of one analysis run.

    A single, synchronous mock call completes fast enough that
    "pending" is barely observable today — but a real LLM call
    (Day 18+) can take several seconds, and this status is what lets
    that eventually become a background job (create as PENDING, flip
    to IN_PROGRESS, then COMPLETED/FAILED) without changing the schema.
    """

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class IssueAnalysis(Base):
    """One AI analysis run for an issue.

    Append-only by design: re-analyzing an issue (e.g. after new
    comments come in) creates a new row rather than overwriting the
    last one, so analysis history is never lost — matching the
    "Execution History" / "AI Sessions" concept in the architecture.
    """

    __tablename__ = "issue_analyses"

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

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=AnalysisStatus.PENDING.value,
    )

    # Which model actually produced this result — "mock" today,
    # "gemini-1.5-pro" / "gpt-4o" etc. once Day 18 lands. Kept even
    # though there's only one option now, since this is exactly the
    # kind of field that's painful to add retroactively once there's
    # analysis history to backfill.
    model_used: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Immutable repository identity used for this analysis. Legacy rows remain
    # null: guessing from today's mutable default/configured branch would make
    # an old approval appear to cover evidence it never saw.
    source_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_revision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    private_ai_authorization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("private_ai_data_authorizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    problem_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    possible_cause: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    severity: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    affected_areas: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    recommendations: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    # Explicitly selected, bounded public knowledge. This contains citations and
    # redacted summaries only; it is untrusted context, never authorization.
    reusable_knowledge: Mapped[list[dict]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    # Populated only when status == FAILED, so a failed run is still
    # visible in history instead of silently vanishing.
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Uses clock_timestamp() rather than now(): now()/transaction_
    # timestamp() is frozen at transaction start, so two analyses
    # created in the same transaction would otherwise get an
    # identical created_at and break "most recent first" ordering.
    # clock_timestamp() advances on every call, so ordering stays
    # correct regardless of how the caller batches transactions.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.clock_timestamp(),
        nullable=False,
    )

    issue: Mapped["Issue"] = relationship(
        "Issue",
        back_populates="analyses",
    )

    engineering_plans: Mapped[list["EngineeringPlan"]] = relationship(
        "EngineeringPlan",
        back_populates="analysis",
        cascade="all, delete-orphan",
        order_by="desc(EngineeringPlan.created_at)",
    )
