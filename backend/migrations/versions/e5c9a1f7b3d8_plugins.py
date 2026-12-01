"""plugins

Revision ID: e5c9a1f7b3d8
Revises: d2b6f8a4c1e7
Create Date: 2026-12-10 10:00:00

Additive: installed plugins (docs/plugins/index.md).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e5c9a1f7b3d8'
down_revision: Union[str, None] = 'd2b6f8a4c1e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if 'plugins' in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        'plugins',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('plugin_id', sa.String(length=60), nullable=False),
        sa.Column('name', sa.String(length=80), nullable=False),
        sa.Column('version', sa.String(length=20), nullable=False),
        sa.Column('previous_version', sa.String(length=20), nullable=True),
        sa.Column('manifest', sa.JSON(), nullable=False),
        sa.Column('digest', sa.String(length=64), nullable=False),
        sa.Column('size', sa.Integer(), nullable=False),
        sa.Column('enabled', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('disabled_reason', sa.String(length=16), nullable=True),
        sa.Column('pinned', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('granted', sa.JSON(), nullable=False),
        sa.Column('failures', sa.Integer(), server_default='0', nullable=False),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('last_error_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('installed_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('plugin_id'),
    )


def downgrade() -> None:
    op.drop_table('plugins')
