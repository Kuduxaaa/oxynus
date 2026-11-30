"""bounty sync runs

Revision ID: d1b7e4a9c3f6
Revises: c8f3a6d2e9b5
Create Date: 2026-12-04 15:00:00

Additive: a record of every read from a bug bounty platform.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd1b7e4a9c3f6'
down_revision: Union[str, None] = 'c8f3a6d2e9b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if 'bounty_sync_runs' in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        'bounty_sync_runs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('account_id', sa.Integer(), sa.ForeignKey('bounty_accounts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('kind', sa.String(length=16), nullable=False),
        sa.Column('program_id', sa.Integer(), sa.ForeignKey('bounty_programs.id', ondelete='SET NULL'), nullable=True),
        sa.Column('trigger', sa.String(length=16), server_default='user', nullable=False),
        sa.Column('outcome', sa.String(length=16), nullable=False),
        sa.Column('counts', sa.JSON(), nullable=False),
        sa.Column('error_code', sa.String(length=32), nullable=True),
        sa.Column('error', sa.String(length=500), nullable=True),
        sa.Column('drift', sa.JSON(), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_bounty_sync_run_account', 'bounty_sync_runs', ['account_id', 'id'])


def downgrade() -> None:
    op.drop_index('ix_bounty_sync_run_account', table_name='bounty_sync_runs')
    op.drop_table('bounty_sync_runs')
