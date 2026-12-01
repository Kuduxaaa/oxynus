"""webhooks

Revision ID: f2d4b6a8c0e1
Revises: e5c9a1f7b3d8
Create Date: 2026-12-11 10:00:00

Additive: outgoing webhooks and their deliveries (docs/guides/webhooks.md).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f2d4b6a8c0e1'
down_revision: Union[str, None] = 'e5c9a1f7b3d8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    tables = sa.inspect(op.get_bind()).get_table_names()

    if 'webhooks' not in tables:
        op.create_table(
            'webhooks',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('name', sa.String(length=80), nullable=False),
            sa.Column('url', sa.String(length=2000), nullable=False),
            sa.Column('mode', sa.String(length=8), server_default='remote', nullable=False),
            sa.Column('host', sa.String(length=255), nullable=True),
            sa.Column('port', sa.Integer(), nullable=True),
            sa.Column('format', sa.String(length=10), server_default='phantom', nullable=False),
            sa.Column('events', sa.JSON(), nullable=False),
            sa.Column('vault_ids', sa.JSON(), nullable=True),
            sa.Column('secret', sa.Text(), nullable=False),
            sa.Column('enabled', sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'webhook_deliveries' not in tables:
        op.create_table(
            'webhook_deliveries',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('webhook_id', sa.Integer(), nullable=False),
            sa.Column('delivery_id', sa.String(length=36), nullable=False),
            sa.Column('event', sa.String(length=40), nullable=False),
            sa.Column('vault_id', sa.Integer(), nullable=True),
            sa.Column('payload', sa.JSON(), nullable=False),
            sa.Column('status', sa.String(length=12), server_default='pending', nullable=False),
            sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
            sa.Column('response_code', sa.Integer(), nullable=True),
            sa.Column('error', sa.String(length=300), nullable=True),
            sa.Column('next_attempt_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(['webhook_id'], ['webhooks.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('delivery_id'),
        )
        op.create_index('ix_webhook_delivery_due', 'webhook_deliveries', ['status', 'next_attempt_at'])
        op.create_index('ix_webhook_delivery_hook', 'webhook_deliveries', ['webhook_id', 'id'])


def downgrade() -> None:
    op.drop_index('ix_webhook_delivery_hook', table_name='webhook_deliveries')
    op.drop_index('ix_webhook_delivery_due', table_name='webhook_deliveries')
    op.drop_table('webhook_deliveries')
    op.drop_table('webhooks')
