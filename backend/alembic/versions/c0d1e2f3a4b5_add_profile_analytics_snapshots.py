"""Add durable, account-scoped Profile analytics snapshots.

Revision ID: c0d1e2f3a4b5
Revises: b9c0d1e2f3a4
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "c0d1e2f3a4b5"
down_revision = "b9c0d1e2f3a4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "profile_analytics_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("github_account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("period_days", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=80), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_partial", sa.Boolean(), nullable=False),
        sa.Column("error_status", sa.String(length=80), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["github_account_id"], ["github_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "github_account_id", "period_days", "source",
            name="uq_profile_analytics_snapshot_scope",
        ),
    )
    op.create_index(
        op.f("ix_profile_analytics_snapshots_github_account_id"),
        "profile_analytics_snapshots", ["github_account_id"], unique=False,
    )
    op.create_index(
        op.f("ix_profile_analytics_snapshots_expires_at"),
        "profile_analytics_snapshots", ["expires_at"], unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_profile_analytics_snapshots_expires_at"), table_name="profile_analytics_snapshots")
    op.drop_index(op.f("ix_profile_analytics_snapshots_github_account_id"), table_name="profile_analytics_snapshots")
    op.drop_table("profile_analytics_snapshots")
