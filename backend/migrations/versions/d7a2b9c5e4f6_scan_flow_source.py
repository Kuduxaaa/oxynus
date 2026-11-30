"""scan flow source

Revision ID: d7a2b9c5e4f6
Revises: c6f1a8b4d3e5
Create Date: 2026-12-01 08:00:00

Requests a scan sent can be kept in the history with source `scan`.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd7a2b9c5e4f6'
down_revision: Union[str, None] = 'c6f1a8b4d3e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_SOURCE = sa.Enum('PROXY', 'REPLAY', 'IMPORT', 'INTRUDER', name='flowsource')

NEW_SOURCE = sa.Enum('PROXY', 'REPLAY', 'IMPORT', 'INTRUDER', 'SCAN', name='flowsource')


def upgrade() -> None:
    if op.get_bind().dialect.name == 'postgresql':
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE flowsource ADD VALUE IF NOT EXISTS 'SCAN'")
    else:
        with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
            batch_op.alter_column('source', existing_type=OLD_SOURCE, type_=NEW_SOURCE, existing_nullable=False)


def downgrade() -> None:
    op.execute("DELETE FROM proxy_flows WHERE source = 'SCAN'")

    if op.get_bind().dialect.name != 'postgresql':
        with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
            batch_op.alter_column('source', existing_type=NEW_SOURCE, type_=OLD_SOURCE, existing_nullable=False)
