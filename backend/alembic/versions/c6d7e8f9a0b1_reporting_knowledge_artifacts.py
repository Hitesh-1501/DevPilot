"""Add evidence reports and public solution knowledge.

Revision ID: c6d7e8f9a0b1
Revises: b5c6d7e8f9a0
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c6d7e8f9a0b1"
down_revision = "b5c6d7e8f9a0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workflow_report_artifacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workflow_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("github_account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("evidence_digest", sa.String(length=64), nullable=False),
        sa.Column("source_branch", sa.String(length=255), nullable=True),
        sa.Column("source_revision", sa.String(length=64), nullable=True),
        sa.Column("outcome", sa.String(length=40), nullable=False),
        sa.Column("artifact", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.ForeignKeyConstraint(["github_account_id"], ["github_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflow_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workflow_id", "evidence_digest", name="uq_workflow_report_evidence"),
        sa.UniqueConstraint("workflow_id", "version", name="uq_workflow_report_version"),
    )
    for column in ("workflow_id", "repository_id", "github_account_id"):
        op.create_index(f"ix_workflow_report_artifacts_{column}", "workflow_report_artifacts", [column])

    op.create_table(
        "solution_knowledge",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("report_artifact_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workflow_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("github_account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_digest", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("keywords", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("source_revision", sa.String(length=64), nullable=True),
        sa.Column("trust_label", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.ForeignKeyConstraint(["github_account_id"], ["github_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["report_artifact_id"], ["workflow_report_artifacts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflow_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("repository_id", "report_artifact_id", name="uq_solution_knowledge_report"),
    )
    for column in ("workflow_id", "repository_id", "github_account_id"):
        op.create_index(f"ix_solution_knowledge_{column}", "solution_knowledge", [column])


def downgrade() -> None:
    for column in ("github_account_id", "repository_id", "workflow_id"):
        op.drop_index(f"ix_solution_knowledge_{column}", table_name="solution_knowledge")
    op.drop_table("solution_knowledge")
    for column in ("github_account_id", "repository_id", "workflow_id"):
        op.drop_index(f"ix_workflow_report_artifacts_{column}", table_name="workflow_report_artifacts")
    op.drop_table("workflow_report_artifacts")
