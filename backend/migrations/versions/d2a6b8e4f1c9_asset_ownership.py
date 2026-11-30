"""asset ownership

Revision ID: d2a6b8e4f1c9
Revises: c1f5a9d3e7b2
Create Date: 2026-12-02 12:00:00

Additive: whether an asset's ownership was verified, how, and when.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd2a6b8e4f1c9'
down_revision: Union[str, None] = 'c1f5a9d3e7b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('research_assets') as batch:
        batch.add_column(sa.Column('ownership', sa.String(12), nullable=False, server_default='unverified'))
        batch.add_column(sa.Column('ownership_method', sa.String(16), nullable=True))
        batch.add_column(sa.Column('ownership_note', sa.String(300), nullable=True))
        batch.add_column(sa.Column('ownership_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('research_assets') as batch:
        batch.drop_column('ownership_at')
        batch.drop_column('ownership_note')
        batch.drop_column('ownership_method')
        batch.drop_column('ownership')
