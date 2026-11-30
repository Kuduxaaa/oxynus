"""cve records

Revision ID: e3b7c9f5a2d1
Revises: d2a6b8e4f1c9
Create Date: 2026-12-02 15:00:00

Additive: cached NVD, EPSS and KEV data per CVE.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e3b7c9f5a2d1'
down_revision: Union[str, None] = 'd2a6b8e4f1c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'cve_records',
        sa.Column('cve_id', sa.String(32), primary_key=True),
        sa.Column('nvd', sa.JSON(), nullable=True),
        sa.Column('epss', sa.JSON(), nullable=True),
        sa.Column('kev', sa.JSON(), nullable=True),
        sa.Column('errors', sa.JSON(), nullable=True),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('cve_records')
