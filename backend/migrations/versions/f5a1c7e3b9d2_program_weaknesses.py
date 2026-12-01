"""program weaknesses and reward exclusions

Revision ID: f5a1c7e3b9d2
Revises: e2c8f5b1a7d4
Create Date: 2026-12-05 10:00:00

Additive: the weakness types a program lists and the report categories
it excludes from rewards, as last read from the platform.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f5a1c7e3b9d2'
down_revision: Union[str, None] = 'e2c8f5b1a7d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {column['name'] for column in sa.inspect(op.get_bind()).get_columns('bounty_programs')}
    missing = [column for column in (sa.Column('weaknesses', sa.JSON(), nullable=True), sa.Column('exclusions', sa.JSON(), nullable=True)) if column.name not in columns]

    if missing:
        with op.batch_alter_table('bounty_programs') as batch:
            for column in missing:
                batch.add_column(column)


def downgrade() -> None:
    with op.batch_alter_table('bounty_programs') as batch:
        batch.drop_column('exclusions')
        batch.drop_column('weaknesses')
