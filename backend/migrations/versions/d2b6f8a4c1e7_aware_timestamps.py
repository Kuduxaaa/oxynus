"""aware timestamps

Revision ID: d2b6f8a4c1e7
Revises: c4e8a2d6f1b3
Create Date: 2026-12-09 10:00:00

The last two timestamp columns without a time zone gain one, like every
other timestamp, so PostgreSQL accepts the aware values the code writes.
SQLite stores both the same way.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd2b6f8a4c1e7'
down_revision: Union[str, None] = 'c4e8a2d6f1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = (('targets', 'last_scanned_at'), ('workflows', 'last_executed_at'))


def _retype(aware: bool) -> None:
    """
    Give both columns, or take from them, a time zone.
    """

    for table, column in COLUMNS:
        with op.batch_alter_table(table) as batch:
            batch.alter_column(
                column,
                existing_type = sa.DateTime(timezone=not aware),
                type_         = sa.DateTime(timezone=aware),
                existing_nullable = True,
            )


def upgrade() -> None:
    _retype(True)


def downgrade() -> None:
    _retype(False)
