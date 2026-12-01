"""testing approvals

Revision ID: a9e4c2f6d8b1
Revises: f5a1c7e3b9d2
Create Date: 2026-12-06 10:00:00

Additive: requests by agents to start scans and Intruder attacks, kept
until the user approves or denies them.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a9e4c2f6d8b1'
down_revision: Union[str, None] = 'f5a1c7e3b9d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if 'testing_approvals' in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        'testing_approvals',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('operation', sa.String(16), nullable=False),
        sa.Column('host', sa.String(255), nullable=False),
        sa.Column('token_id', sa.Integer(), nullable=True),
        sa.Column('agent_id', sa.Integer(), nullable=True),
        sa.Column('agent_label', sa.String(120), nullable=True),
        sa.Column('status', sa.String(12), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_testing_approval_match', 'testing_approvals', ['vault_id', 'operation', 'host', 'status'])


def downgrade() -> None:
    op.drop_index('ix_testing_approval_match', table_name='testing_approvals')
    op.drop_table('testing_approvals')
