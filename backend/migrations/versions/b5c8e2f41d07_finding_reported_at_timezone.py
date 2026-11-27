"""finding reported_at with time zone

`Finding.reported_at` is set to an aware UTC datetime (the API and
`Finding.mark_reported()`), so the column stores the time zone like every
other timestamp. Existing values were written as UTC and are read as UTC.

Revision ID: b5c8e2f41d07
Revises: e7b3d1a90c42
Create Date: 2026-11-27 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b5c8e2f41d07'
down_revision: Union[str, Sequence[str], None] = 'e7b3d1a90c42'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('findings', schema=None) as batch_op:
        batch_op.alter_column(
            'reported_at',
            existing_type     = sa.DateTime(),
            type_             = sa.DateTime(timezone=True),
            existing_nullable = True,
            postgresql_using  = "reported_at AT TIME ZONE 'UTC'",
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('findings', schema=None) as batch_op:
        batch_op.alter_column(
            'reported_at',
            existing_type     = sa.DateTime(timezone=True),
            type_             = sa.DateTime(),
            existing_nullable = True,
            postgresql_using  = "reported_at AT TIME ZONE 'UTC'",
        )
