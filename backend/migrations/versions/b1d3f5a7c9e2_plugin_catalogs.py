"""plugin catalogs

Revision ID: b1d3f5a7c9e2
Revises: a0c2e4f6b8d1
Create Date: 2026-12-19 10:00:00

Additive: plugin catalogs the user adds (docs/plugins/catalog.md).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b1d3f5a7c9e2'
down_revision: Union[str, None] = 'a0c2e4f6b8d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if 'plugin_catalogs' in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        'plugin_catalogs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(length=80), nullable=False),
        sa.Column('url', sa.String(length=500), nullable=False),
        sa.Column('entries', sa.JSON(), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error', sa.String(length=300), nullable=True),
        sa.Column('added_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('url'),
    )


def downgrade() -> None:
    op.drop_table('plugin_catalogs')
