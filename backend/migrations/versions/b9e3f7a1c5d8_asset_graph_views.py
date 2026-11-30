"""asset graph views

Revision ID: b9e3f7a1c5d8
Revises: a8d2e6f9b4c7
Create Date: 2026-12-01 22:00:00

Additive: named, saved states of the asset graph per vault.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b9e3f7a1c5d8'
down_revision: Union[str, None] = 'a8d2e6f9b4c7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'asset_graph_views',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('state', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('vault_id', 'name', name='uq_asset_graph_view_name'),
    )
    op.create_index('ix_asset_graph_views_vault_id', 'asset_graph_views', ['vault_id'])


def downgrade() -> None:
    op.drop_index('ix_asset_graph_views_vault_id', table_name='asset_graph_views')
    op.drop_table('asset_graph_views')
