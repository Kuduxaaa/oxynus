"""program pictures

Revision ID: d4f6a8c0e2b5
Revises: c2e4a6b8d0f3
Create Date: 2026-12-21 10:00:00

Additive: the pictures Phantom downloaded for programs
(docs/guides/programs.md, "Pictures").
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd4f6a8c0e2b5'
down_revision: Union[str, None] = 'c2e4a6b8d0f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if 'program_pictures' in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        'program_pictures',
        sa.Column('program_id', sa.Integer(), sa.ForeignKey('bounty_programs.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('data', sa.LargeBinary(), nullable=True),
        sa.Column('mime', sa.String(32), nullable=True),
        sa.Column('source_url', sa.String(1000), nullable=False),
        sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('program_pictures')
