from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.repository import Repository


class GitHubAccount(Base):
    __tablename__ = "github_accounts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    github_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        index=True,
        nullable=False,
    )

    github_username: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    access_token: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    access_token_ciphertext: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    access_token_nonce: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    access_token_key_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    granted_scopes: Mapped[list[str]] = mapped_column(
        JSONB,
        default=list,
        server_default=text("'[]'::jsonb"),
        nullable=False,
    )
    connection_status: Mapped[str] = mapped_column(
        String(40),
        default="identity_only",
        server_default="identity_only",
        nullable=False,
    )
    last_access_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_sync_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_sync_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last_sync_error_category: Mapped[str | None] = mapped_column(String(80), nullable=True)

    avatar_url: Mapped[str | None] = mapped_column(
        String(2048),
        nullable=True,
    )

    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="github_account",
    )
    
    repositories: Mapped[list["Repository"]] = relationship(
        "Repository",
        back_populates="github_account",
        cascade="all, delete-orphan",
    )
