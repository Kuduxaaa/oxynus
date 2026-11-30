"""notifications

Revision ID: e6b9c4d7f2a5
Revises: d5a8b3c6e1f4
Create Date: 2026-12-01 15:00:00

Additive: in-app notifications with deduplication.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e6b9c4d7f2a5'
down_revision: Union[str, None] = 'd5a8b3c6e1f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=True),
        sa.Column('kind', sa.String(24), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('body', sa.Text(), nullable=True),
        sa.Column('link', sa.String(300), nullable=True),
        sa.Column('dedupe_key', sa.String(200), nullable=False),
        sa.Column('count', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_notification_unread', 'notifications', ['read_at', 'updated_at'])
    op.create_index('ix_notification_key', 'notifications', ['dedupe_key', 'updated_at'])


def downgrade() -> None:
    op.drop_index('ix_notification_key', table_name='notifications')
    op.drop_index('ix_notification_unread', table_name='notifications')
    op.drop_table('notifications')
