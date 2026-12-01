"""bounty accounts, programs and scope snapshots

Revision ID: e8b3c1d6f5a7
Revises: d7a2b9c5e4f6
Create Date: 2026-12-01 09:00:00

Additive: provider accounts (encrypted tokens), the programs they can
see, and immutable scope snapshots with their differences.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e8b3c1d6f5a7'
down_revision: Union[str, None] = 'd7a2b9c5e4f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'bounty_accounts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('provider', sa.String(24), nullable=False),
        sa.Column('label', sa.String(80), nullable=False),
        sa.Column('username', sa.String(120), nullable=False),
        sa.Column('secret', sa.Text(), nullable=False),
        sa.Column('status', sa.String(16), nullable=False, server_default='unknown'),
        sa.Column('status_message', sa.String(300), nullable=True),
        sa.Column('checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('synced_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        'bounty_programs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('account_id', sa.Integer(), sa.ForeignKey('bounty_accounts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('provider', sa.String(24), nullable=False),
        sa.Column('provider_id', sa.String(64), nullable=False),
        sa.Column('handle', sa.String(120), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('url', sa.String(500), nullable=False),
        sa.Column('visibility', sa.String(12), nullable=False, server_default='unknown'),
        sa.Column('submissions', sa.String(12), nullable=False, server_default='unknown'),
        sa.Column('offers_bounties', sa.Boolean(), nullable=True),
        sa.Column('currency', sa.String(8), nullable=True),
        sa.Column('policy', sa.Text(), nullable=True),
        sa.Column('raw', sa.JSON(), nullable=False),
        sa.Column('listed', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('watched', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='SET NULL'), nullable=True),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('scope_fetched_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('account_id', 'handle', name='uq_bounty_program_handle'),
    )
    op.create_index('ix_bounty_program_vault', 'bounty_programs', ['vault_id'])
    op.create_table(
        'bounty_scope_snapshots',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('program_id', sa.Integer(), sa.ForeignKey('bounty_programs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('items', sa.JSON(), nullable=False),
        sa.Column('checksum', sa.String(64), nullable=False),
        sa.Column('diff', sa.JSON(), nullable=True),
        sa.Column('widened', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('adopted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_bounty_snapshot_program', 'bounty_scope_snapshots', ['program_id', 'id'])


def downgrade() -> None:
    op.drop_index('ix_bounty_snapshot_program', table_name='bounty_scope_snapshots')
    op.drop_table('bounty_scope_snapshots')
    op.drop_index('ix_bounty_program_vault', table_name='bounty_programs')
    op.drop_table('bounty_programs')
    op.drop_table('bounty_accounts')
