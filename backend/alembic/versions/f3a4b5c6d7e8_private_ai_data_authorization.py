"""private AI data authorization provenance

Revision ID: f3a4b5c6d7e8
Revises: e2f3a4b5c6d7
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "f3a4b5c6d7e8"
down_revision = "e2f3a4b5c6d7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "private_ai_data_authorizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("github_account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("repository_visibility", sa.String(length=20), nullable=False),
        sa.Column("provider_identifier", sa.String(length=100), nullable=False),
        sa.Column("data_categories", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("authorization_action", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.ForeignKeyConstraint(["github_account_id"], ["github_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_private_ai_data_authorizations_user_id", "private_ai_data_authorizations", ["user_id"])
    op.create_index("ix_private_ai_data_authorizations_github_account_id", "private_ai_data_authorizations", ["github_account_id"])
    op.create_index("ix_private_ai_data_authorizations_repository_id", "private_ai_data_authorizations", ["repository_id"])
    op.add_column(
        "issue_analyses",
        sa.Column("private_ai_authorization_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_issue_analyses_private_ai_authorization_id",
        "issue_analyses",
        "private_ai_data_authorizations",
        ["private_ai_authorization_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_issue_analyses_private_ai_authorization_id", "issue_analyses", ["private_ai_authorization_id"])


def downgrade() -> None:
    op.drop_index("ix_issue_analyses_private_ai_authorization_id", table_name="issue_analyses")
    op.drop_constraint("fk_issue_analyses_private_ai_authorization_id", "issue_analyses", type_="foreignkey")
    op.drop_column("issue_analyses", "private_ai_authorization_id")
    op.drop_index("ix_private_ai_data_authorizations_repository_id", table_name="private_ai_data_authorizations")
    op.drop_index("ix_private_ai_data_authorizations_github_account_id", table_name="private_ai_data_authorizations")
    op.drop_index("ix_private_ai_data_authorizations_user_id", table_name="private_ai_data_authorizations")
    op.drop_table("private_ai_data_authorizations")
