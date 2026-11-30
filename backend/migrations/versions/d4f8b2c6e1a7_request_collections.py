"""request collections

Revision ID: d4f8b2c6e1a7
Revises: c3e7a1d5f9b2
Create Date: 2026-11-30 16:00:00

Additive: two new tables, collections of reusable request definitions
per vault and their items.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd4f8b2c6e1a7'
down_revision: Union[str, None] = 'c3e7a1d5f9b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'request_collections',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('description', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_request_collections_vault', 'request_collections', ['vault_id'])

    op.create_table(
        'request_collection_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('collection_id', sa.Integer(), sa.ForeignKey('request_collections.id', ondelete='CASCADE'), nullable=False),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('raw', sa.Text(), nullable=False),
        sa.Column('scheme', sa.String(8), nullable=False),
        sa.Column('host', sa.String(255), nullable=True),
        sa.Column('port', sa.Integer(), nullable=True),
        sa.Column('follow_redirects', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('timeout', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('update_content_length', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('actor', sa.String(8), nullable=False, server_default='user'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_request_collection_items_collection', 'request_collection_items', ['collection_id', 'position'])


def downgrade() -> None:
    op.drop_index('ix_request_collection_items_collection', table_name='request_collection_items')
    op.drop_table('request_collection_items')
    op.drop_index('ix_request_collections_vault', table_name='request_collections')
    op.drop_table('request_collections')
