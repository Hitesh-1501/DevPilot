"""Add immutable plan decisions and idempotent workflow event keys.

Revision ID: b5c6d7e8f9a0
Revises: a4b5c6d7e8f9
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "b5c6d7e8f9a0"
down_revision = "a4b5c6d7e8f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "engineering_plan_decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("plan_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("plan_digest", sa.String(length=64), nullable=False),
        sa.Column("source_branch", sa.String(length=255), nullable=True),
        sa.Column("source_revision", sa.String(length=64), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["plan_id"], ["engineering_plans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_id", name="uq_engineering_plan_decision"),
    )
    op.create_index("ix_engineering_plan_decisions_plan_id", "engineering_plan_decisions", ["plan_id"])
    op.create_index("ix_engineering_plan_decisions_actor_user_id", "engineering_plan_decisions", ["actor_user_id"])
    op.add_column("workflow_events", sa.Column("event_key", sa.String(length=160), nullable=True))
    op.create_unique_constraint("uq_workflow_event_key", "workflow_events", ["run_id", "event_key"])


def downgrade() -> None:
    op.drop_constraint("uq_workflow_event_key", "workflow_events", type_="unique")
    op.drop_column("workflow_events", "event_key")
    op.drop_index("ix_engineering_plan_decisions_actor_user_id", table_name="engineering_plan_decisions")
    op.drop_index("ix_engineering_plan_decisions_plan_id", table_name="engineering_plan_decisions")
    op.drop_table("engineering_plan_decisions")
