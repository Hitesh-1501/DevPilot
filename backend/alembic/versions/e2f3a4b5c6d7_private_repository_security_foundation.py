"""private repository security foundation

Revision ID: e2f3a4b5c6d7
Revises: d1e2f3a4b5c6
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "e2f3a4b5c6d7"
down_revision = "d1e2f3a4b5c6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("github_accounts", sa.Column("access_token_ciphertext", sa.Text(), nullable=True))
    op.add_column("github_accounts", sa.Column("access_token_nonce", sa.String(length=64), nullable=True))
    op.add_column("github_accounts", sa.Column("access_token_key_id", sa.String(length=100), nullable=True))
    op.add_column("github_accounts", sa.Column("granted_scopes", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False))
    op.add_column("github_accounts", sa.Column("connection_status", sa.String(length=40), server_default="identity_only", nullable=False))
    op.add_column("github_accounts", sa.Column("last_access_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("github_accounts", sa.Column("last_sync_completed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("github_accounts", sa.Column("last_sync_status", sa.String(length=40), nullable=True))
    op.add_column("github_accounts", sa.Column("last_sync_error_category", sa.String(length=80), nullable=True))
    op.alter_column("github_accounts", "access_token", existing_type=sa.Text(), nullable=True)

    op.drop_index("ix_repositories_github_id", table_name="repositories")
    op.create_index("ix_repositories_github_id", "repositories", ["github_id"], unique=False)
    op.create_unique_constraint(
        "uq_repositories_account_github_id", "repositories", ["github_account_id", "github_id"]
    )
    op.add_column("repositories", sa.Column("availability_status", sa.String(length=32), server_default="available", nullable=False))
    op.add_column("repositories", sa.Column("last_access_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("repositories", sa.Column("unavailable_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    # Downgrade is safe only before encrypted-only records are created or after
    # the documented restore-plaintext procedure has populated access_token.
    connection = op.get_bind()
    missing_plaintext = connection.execute(
        sa.text("SELECT count(*) FROM github_accounts WHERE access_token IS NULL")
    ).scalar_one()
    if missing_plaintext:
        raise RuntimeError(
            "Cannot downgrade while encrypted-only GitHub tokens exist. Run the documented restore-plaintext procedure first."
        )

    # A duplicate GitHub id across accounts cannot be represented by the
    # legacy global-identity schema. Check before changing any repository DDL.
    duplicate = connection.execute(sa.text(
        "SELECT github_id FROM repositories GROUP BY github_id HAVING count(*) > 1 LIMIT 1"
    )).first()
    if duplicate:
        raise RuntimeError("Cannot downgrade while account-scoped duplicate GitHub repository IDs exist.")

    op.drop_column("repositories", "unavailable_at")
    op.drop_column("repositories", "last_access_verified_at")
    op.drop_column("repositories", "availability_status")
    op.drop_constraint("uq_repositories_account_github_id", "repositories", type_="unique")
    op.drop_index("ix_repositories_github_id", table_name="repositories")
    op.create_index("ix_repositories_github_id", "repositories", ["github_id"], unique=True)

    op.alter_column("github_accounts", "access_token", existing_type=sa.Text(), nullable=False)
    op.drop_column("github_accounts", "last_sync_error_category")
    op.drop_column("github_accounts", "last_sync_status")
    op.drop_column("github_accounts", "last_sync_completed_at")
    op.drop_column("github_accounts", "last_access_verified_at")
    op.drop_column("github_accounts", "connection_status")
    op.drop_column("github_accounts", "granted_scopes")
    op.drop_column("github_accounts", "access_token_key_id")
    op.drop_column("github_accounts", "access_token_nonce")
    op.drop_column("github_accounts", "access_token_ciphertext")
