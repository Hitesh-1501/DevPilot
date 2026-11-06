"""Add evidence-linked issue, solution and lesson knowledge fields.

Revision ID: d7e8f9a0b1c2
Revises: c6d7e8f9a0b1
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "d7e8f9a0b1c2"
down_revision = "c6d7e8f9a0b1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "solution_knowledge",
        sa.Column("issue_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "solution_knowledge",
        sa.Column("review_decision_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "solution_knowledge",
        sa.Column("publication_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "solution_knowledge",
        sa.Column("schema_version", sa.Integer(), server_default="1", nullable=False),
    )
    op.add_column(
        "solution_knowledge",
        sa.Column(
            "issue_context", postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"), nullable=False,
        ),
    )
    op.add_column("solution_knowledge", sa.Column("solution_summary", sa.Text(), nullable=True))
    op.add_column(
        "solution_knowledge",
        sa.Column(
            "lessons_learned", postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"), nullable=False,
        ),
    )
    op.add_column(
        "solution_knowledge",
        sa.Column(
            "provenance", postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"), nullable=False,
        ),
    )
    op.create_foreign_key(
        "fk_solution_knowledge_issue", "solution_knowledge", "issues",
        ["issue_id"], ["id"], ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_solution_knowledge_review", "solution_knowledge", "workflow_review_decisions",
        ["review_decision_id"], ["id"], ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_solution_knowledge_publication", "solution_knowledge", "workflow_publications",
        ["publication_id"], ["id"], ondelete="SET NULL",
    )
    op.create_index("ix_solution_knowledge_issue_id", "solution_knowledge", ["issue_id"])


def downgrade() -> None:
    op.drop_index("ix_solution_knowledge_issue_id", table_name="solution_knowledge")
    op.drop_constraint("fk_solution_knowledge_publication", "solution_knowledge", type_="foreignkey")
    op.drop_constraint("fk_solution_knowledge_review", "solution_knowledge", type_="foreignkey")
    op.drop_constraint("fk_solution_knowledge_issue", "solution_knowledge", type_="foreignkey")
    for column in (
        "provenance", "lessons_learned", "solution_summary", "issue_context",
        "schema_version", "publication_id", "review_decision_id", "issue_id",
    ):
        op.drop_column("solution_knowledge", column)
