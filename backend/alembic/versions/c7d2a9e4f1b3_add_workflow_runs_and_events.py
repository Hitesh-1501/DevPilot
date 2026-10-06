"""add workflow runs and events

Revision ID: c7d2a9e4f1b3
Revises: 121c89de30b6
Create Date: 2026-10-04 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'c7d2a9e4f1b3'
down_revision: Union[str, Sequence[str], None] = '121c89de30b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'workflow_runs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('repository_id', sa.UUID(), nullable=False),
        sa.Column('issue_id', sa.UUID(), nullable=False),
        sa.Column('plan_id', sa.UUID(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('current_stage', sa.String(length=40), nullable=True),
        sa.Column('current_task_id', sa.String(length=50), nullable=True),
        sa.Column('stage_status', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('tasks', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('context', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('errors', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('clock_timestamp()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('clock_timestamp()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['repository_id'], ['repositories.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['issue_id'], ['issues.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['plan_id'], ['engineering_plans.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_workflow_runs_repository_id'), 'workflow_runs', ['repository_id'])
    op.create_index(op.f('ix_workflow_runs_issue_id'), 'workflow_runs', ['issue_id'])
    op.create_index(op.f('ix_workflow_runs_plan_id'), 'workflow_runs', ['plan_id'])

    op.create_table(
        'workflow_events',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('run_id', sa.UUID(), nullable=False),
        sa.Column('sequence', sa.Integer(), nullable=False),
        sa.Column('stage', sa.String(length=40), nullable=False),
        sa.Column('agent', sa.String(length=80), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('clock_timestamp()'), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['workflow_runs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('run_id', 'sequence', name='uq_workflow_event_sequence'),
    )
    op.create_index(op.f('ix_workflow_events_run_id'), 'workflow_events', ['run_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_workflow_events_run_id'), table_name='workflow_events')
    op.drop_table('workflow_events')
    op.drop_index(op.f('ix_workflow_runs_plan_id'), table_name='workflow_runs')
    op.drop_index(op.f('ix_workflow_runs_issue_id'), table_name='workflow_runs')
    op.drop_index(op.f('ix_workflow_runs_repository_id'), table_name='workflow_runs')
    op.drop_table('workflow_runs')
