from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.repository import Repository
    from app.models.issue_analysis import IssueAnalysis
    from app.models.engineering_plan import EngineeringPlan


class Issue(Base):
    """A GitHub issue synced into DevPilot for a repository."""

    __tablename__ = "issues"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    github_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        index=True,
        nullable=False,
    )

    number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    body: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    state: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    html_url: Mapped[str] = mapped_column(
        String(2048),
        nullable=False,
    )

    # List of label names, e.g. ["bug", "priority:high"]. Stored as
    # JSONB rather than a join table — labels are managed on GitHub,
    # DevPilot only mirrors them for display/filtering.
    labels: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    author_login: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    assignee_login: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    comments_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    # Timestamps as reported by GitHub for the issue itself.
    github_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    github_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # When DevPilot last synced this issue from GitHub.
    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    repository: Mapped["Repository"] = relationship(
        "Repository",
        back_populates="issues",
    )

    analyses: Mapped[list["IssueAnalysis"]] = relationship(
        "IssueAnalysis",
        back_populates="issue",
        cascade="all, delete-orphan",
        order_by="desc(IssueAnalysis.created_at)",
    )

    engineering_plans: Mapped[list["EngineeringPlan"]] = relationship(
        "EngineeringPlan",
        back_populates="issue",
        cascade="all, delete-orphan",
        order_by="desc(EngineeringPlan.created_at)",
    )
