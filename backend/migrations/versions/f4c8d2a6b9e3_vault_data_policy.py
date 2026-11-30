"""vault data policy

Revision ID: f4c8d2a6b9e3
Revises: e3b7c9f5a2d1
Create Date: 2026-12-02 18:00:00

Additive: per-engagement retention and secure deletion settings.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f4c8d2a6b9e3'
down_revision: Union[str, None] = 'e3b7c9f5a2d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('vaults') as batch:
        batch.add_column(sa.Column('data_policy', sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('vaults') as batch:
        batch.drop_column('data_policy')
