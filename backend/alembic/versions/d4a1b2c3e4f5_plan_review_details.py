"""Add nullable plan review details, preserving historical plans.

Revision ID: d4a1b2c3e4f5
Revises: c7d2a9e4f1b3
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "d4a1b2c3e4f5"
down_revision = "c7d2a9e4f1b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("engineering_plans", sa.Column("review_details", JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("engineering_plans", "review_details")
