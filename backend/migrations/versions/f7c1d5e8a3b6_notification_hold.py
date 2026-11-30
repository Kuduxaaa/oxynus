"""notification hold

Revision ID: f7c1d5e8a3b6
Revises: e6b9c4d7f2a5
Create Date: 2026-12-01 18:00:00

Additive: notifications raised during quiet hours are held until then.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f7c1d5e8a3b6'
down_revision: Union[str, None] = 'e6b9c4d7f2a5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('notifications') as batch:
        batch.add_column(sa.Column('held_until', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('notifications') as batch:
        batch.drop_column('held_until')
