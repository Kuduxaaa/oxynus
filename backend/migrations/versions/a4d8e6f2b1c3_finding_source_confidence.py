"""finding source and confidence

Revision ID: a4d8e6f2b1c3
Revises: f3c7d5e1a9b2
Create Date: 2026-12-01 05:00:00

Additive: findings record how they arrived (scan, manual, agent, import)
and how sure the evidence is (tentative, firm, certain). Findings with a
scan are marked as from a scan; the rest as manual.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a4d8e6f2b1c3'
down_revision: Union[str, None] = 'f3c7d5e1a9b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.add_column(sa.Column('source', sa.String(16), nullable=False, server_default='manual'))
        batch.add_column(sa.Column('confidence', sa.String(12), nullable=False, server_default='firm'))

    op.execute("UPDATE findings SET source = 'scan' WHERE scan_id IS NOT NULL")


def downgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.drop_column('confidence')
        batch.drop_column('source')
