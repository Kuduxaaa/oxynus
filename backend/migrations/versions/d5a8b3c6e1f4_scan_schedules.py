"""scan schedules

Revision ID: d5a8b3c6e1f4
Revises: c4f7a2b5d9e3
Create Date: 2026-12-01 14:00:00

Additive: scans repeated on an interval, each run checked when due.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd5a8b3c6e1f4'
down_revision: Union[str, None] = 'c4f7a2b5d9e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'scan_schedules',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('target_id', sa.Integer(), sa.ForeignKey('targets.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('url', sa.String(2048), nullable=True),
        sa.Column('config', sa.JSON(), nullable=False),
        sa.Column('every_hours', sa.Integer(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('next_run_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('last_run_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_scan_id', sa.Integer(), sa.ForeignKey('scans.id', ondelete='SET NULL'), nullable=True),
        sa.Column('last_outcome', sa.String(16), nullable=True),
        sa.Column('last_message', sa.String(300), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_scan_schedule_due', 'scan_schedules', ['enabled', 'next_run_at'])


def downgrade() -> None:
    op.drop_index('ix_scan_schedule_due', table_name='scan_schedules')
    op.drop_table('scan_schedules')
