"""Add explicit workflow milestones and durable execution attempts.

Revision ID: a4b5c6d7e8f9
Revises: f3a4b5c6d7e8
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "a4b5c6d7e8f9"
down_revision = "f3a4b5c6d7e8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name in ("lifecycle_phase", "coding_status", "downstream_status", "publication_status"):
        op.add_column("workflow_runs", sa.Column(name, sa.String(length=30), nullable=True))
    for name in ("coding_completed_at", "downstream_completed_at", "publication_completed_at"):
        op.add_column("workflow_runs", sa.Column(name, sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "workflow_execution_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(length=30), nullable=False),
        sa.Column("task_id", sa.String(length=50), nullable=True),
        sa.Column("request_id", sa.String(length=80), nullable=True),
        sa.Column("owner_token", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("active_key", sa.String(length=10), nullable=True),
        sa.Column("binding_digest", sa.String(length=64), nullable=False),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("error_code", sa.String(length=80), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["workflow_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id", "active_key", name="uq_workflow_active_attempt"),
        sa.UniqueConstraint("run_id", "kind", "request_id", name="uq_workflow_attempt_request"),
    )
    op.create_index("ix_workflow_execution_attempts_run_id", "workflow_execution_attempts", ["run_id"])


def downgrade() -> None:
    op.drop_index("ix_workflow_execution_attempts_run_id", table_name="workflow_execution_attempts")
    op.drop_table("workflow_execution_attempts")
    for name in ("publication_completed_at", "downstream_completed_at", "coding_completed_at"):
        op.drop_column("workflow_runs", name)
    for name in ("publication_status", "downstream_status", "coding_status", "lifecycle_phase"):
        op.drop_column("workflow_runs", name)
