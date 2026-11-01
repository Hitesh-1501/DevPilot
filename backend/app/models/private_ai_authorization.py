from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class PrivateAIDataAuthorization(Base):
    """Minimal audit record for an explicit private-repository AI disclosure.

    The record deliberately contains no issue text, comments, source excerpts,
    prompt content, credentials, or provider responses.
    """

    __tablename__ = "private_ai_data_authorizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    github_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("github_accounts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    repository_visibility: Mapped[str] = mapped_column(String(20), nullable=False)
    provider_identifier: Mapped[str] = mapped_column(String(100), nullable=False)
    data_categories: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    authorization_action: Mapped[str] = mapped_column(String(40), nullable=False, default="accepted")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False
    )

