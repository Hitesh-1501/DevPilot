"""pin analysis and plan source identity

Revision ID: d1e2f3a4b5c6
Revises: c0d1e2f3a4b5
"""

from alembic import op
import sqlalchemy as sa


revision = "d1e2f3a4b5c6"
down_revision = "c0d1e2f3a4b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("issue_analyses", sa.Column("source_branch", sa.String(length=255), nullable=True))
    op.add_column("issue_analyses", sa.Column("source_revision", sa.String(length=64), nullable=True))
    op.add_column("engineering_plans", sa.Column("source_branch", sa.String(length=255), nullable=True))
    op.add_column("engineering_plans", sa.Column("source_revision", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("engineering_plans", "source_revision")
    op.drop_column("engineering_plans", "source_branch")
    op.drop_column("issue_analyses", "source_revision")
    op.drop_column("issue_analyses", "source_branch")
