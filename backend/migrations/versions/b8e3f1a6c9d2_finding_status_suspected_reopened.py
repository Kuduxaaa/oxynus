"""finding status suspected and reopened

Revision ID: b8e3f1a6c9d2
Revises: a7c2e9f4b1d6
Create Date: 2026-12-01 00:30:00

Adds two finding states: SUSPECTED (a lead not yet confirmed) and
REOPENED (a resolved finding a retest shows is back). On SQLite the
column is a string and needs no change; on PostgreSQL the enum type
gains the values. Downgrading moves findings in those states to NEW and
TRIAGING; PostgreSQL cannot drop enum values, so the type keeps them.
"""

from typing import Sequence, Union

from alembic import op


revision: str = 'b8e3f1a6c9d2'
down_revision: Union[str, None] = 'a7c2e9f4b1d6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if op.get_bind().dialect.name != 'postgresql':
        return

    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE findingstatus ADD VALUE IF NOT EXISTS 'SUSPECTED'")
        op.execute("ALTER TYPE findingstatus ADD VALUE IF NOT EXISTS 'REOPENED'")


def downgrade() -> None:
    op.execute("UPDATE findings SET status = 'NEW' WHERE status = 'SUSPECTED'")
    op.execute("UPDATE findings SET status = 'TRIAGING' WHERE status = 'REOPENED'")
