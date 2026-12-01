"""tracker adapter

Revision ID: a0c2e4f6b8d1
Revises: f9b1d3e5a7c9
Create Date: 2026-12-18 10:00:00

Additive: trackers served by a plugin service adapter
(docs/plugins/contracts.md, Service adapters).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a0c2e4f6b8d1'
down_revision: Union[str, None] = 'f9b1d3e5a7c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    existing = {column['name'] for column in sa.inspect(op.get_bind()).get_columns('trackers')}

    if 'adapter' not in existing:
        with op.batch_alter_table('trackers') as batch:
            batch.add_column(sa.Column('adapter', sa.String(length=102), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('trackers') as batch:
        batch.drop_column('adapter')
