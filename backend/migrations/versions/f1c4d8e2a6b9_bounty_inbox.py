"""bounty scope inbox

Revision ID: f1c4d8e2a6b9
Revises: e8b3c1d6f5a7
Create Date: 2026-12-01 10:00:00

Additive: when the user saw a scope change.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f1c4d8e2a6b9'
down_revision: Union[str, None] = 'e8b3c1d6f5a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('bounty_scope_snapshots') as batch:
        batch.add_column(sa.Column('seen_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('bounty_scope_snapshots') as batch:
        batch.drop_column('seen_at')
