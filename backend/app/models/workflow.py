from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.issue import Issue
    from app.models.publication import WorkflowPublication
    from app.models.repository import Repository


class WorkflowRun(Base):
    """One orchestrated AI workflow for an approved engineering plan."""

    __tablename__ = "workflow_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # User ownership is reached via repository -> github_account -> user.
    repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    issue_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("issues.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engineering_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    current_stage: Mapped[str | None] = mapped_column(String(40), nullable=True)
    current_task_id: Mapped[str | None] = mapped_column(String(50), nullable=True)

    stage_status: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False, default=dict)
    tasks: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    context: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    errors: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.clock_timestamp(),
        onupdate=func.clock_timestamp(),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Nullable milestone columns deliberately preserve legacy rows.  New runs
    # use completed_at only for an overall terminal outcome (published,
    # cancelled, or terminal failure), never for coding completion.
    lifecycle_phase: Mapped[str | None] = mapped_column(String(30), nullable=True)
    coding_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    downstream_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    publication_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    coding_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    downstream_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    publication_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    issue: Mapped["Issue"] = relationship("Issue")
    repository: Mapped["Repository"] = relationship("Repository")
    events: Mapped[list["WorkflowEvent"]] = relationship(
        "WorkflowEvent",
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="WorkflowEvent.sequence",
    )
    execution_attempts: Mapped[list["WorkflowExecutionAttempt"]] = relationship(
        "WorkflowExecutionAttempt", back_populates="run", cascade="all, delete-orphan"
    )
    publication: Mapped["WorkflowPublication | None"] = relationship(
        "WorkflowPublication", uselist=False, viewonly=True
    )


class WorkflowExecutionAttempt(Base):
    """Durable ownership record for one external coding/validation operation."""

    __tablename__ = "workflow_execution_attempts"
    __table_args__ = (
        UniqueConstraint("run_id", "active_key", name="uq_workflow_active_attempt"),
        UniqueConstraint("run_id", "kind", "request_id", name="uq_workflow_attempt_request"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workflow_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    task_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    owner_token: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    # PostgreSQL permits multiple NULL values, so only an active attempt owns
    # the sentinel. Terminal attempts clear it and remain immutable history.
    active_key: Mapped[str | None] = mapped_column(String(10), nullable=True, default="active")
    binding_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    lease_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), onupdate=func.clock_timestamp(), nullable=False
    )

    run: Mapped["WorkflowRun"] = relationship("WorkflowRun", back_populates="execution_attempts")


class WorkflowEvent(Base):
    """One timeline entry of a workflow run."""

    __tablename__ = "workflow_events"
    __table_args__ = (
        UniqueConstraint("run_id", "sequence", name="uq_workflow_event_sequence"),
        UniqueConstraint("run_id", "event_key", name="uq_workflow_event_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workflow_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    # Nullable for historical events. New externally retryable lifecycle events
    # use a sanitized deterministic key so replay cannot duplicate history.
    event_key: Mapped[str | None] = mapped_column(String(160), nullable=True)
    stage: Mapped[str] = mapped_column(String(40), nullable=False)
    agent: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False
    )

    run: Mapped["WorkflowRun"] = relationship("WorkflowRun", back_populates="events")
