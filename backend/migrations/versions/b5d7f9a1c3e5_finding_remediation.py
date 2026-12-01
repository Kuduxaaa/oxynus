"""finding remediation

Revision ID: b5d7f9a1c3e5
Revises: a4c6e8b0d2f3
Create Date: 2026-12-13 10:00:00

Additive: remediation due dates and risk acceptance on findings
(docs/guides/findings.md, Remediation).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b5d7f9a1c3e5'
down_revision: Union[str, None] = 'a4c6e8b0d2f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = (
    ('remediation_due', sa.Date()),
    ('risk_accepted_reason', sa.Text()),
    ('risk_accepted_by', sa.String(length=80)),
    ('risk_accepted_until', sa.Date()),
    ('risk_accepted_at', sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    existing = {column['name'] for column in sa.inspect(op.get_bind()).get_columns('findings')}
    missing = [(name, kind) for name, kind in COLUMNS if name not in existing]

    if missing:
        with op.batch_alter_table('findings') as batch:
            for name, kind in missing:
                batch.add_column(sa.Column(name, kind, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        for name, _ in reversed(COLUMNS):
            batch.drop_column(name)
