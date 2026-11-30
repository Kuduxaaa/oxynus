"""finding assignee

Revision ID: f3c7d5e1a9b2
Revises: e2b6c4d9f1a7
Create Date: 2026-12-01 04:00:00

Additive: findings gain the name of whoever works on them.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f3c7d5e1a9b2'
down_revision: Union[str, None] = 'e2b6c4d9f1a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.add_column(sa.Column('assignee', sa.String(80), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.drop_column('assignee')
