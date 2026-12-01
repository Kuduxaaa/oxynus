"""audit seals

Revision ID: a4c6e8b0d2f3
Revises: f2d4b6a8c0e1
Create Date: 2026-12-12 10:00:00

Additive: sealed blocks of the audit trail (docs/reference/audit.md).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a4c6e8b0d2f3'
down_revision: Union[str, None] = 'f2d4b6a8c0e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if 'audit_seals' in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        'audit_seals',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('log', sa.String(length=24), server_default='agent_audit', nullable=False),
        sa.Column('from_id', sa.Integer(), nullable=False),
        sa.Column('to_id', sa.Integer(), nullable=False),
        sa.Column('rows', sa.Integer(), nullable=False),
        sa.Column('block_hash', sa.String(length=64), nullable=False),
        sa.Column('prev_hash', sa.String(length=64), nullable=False),
        sa.Column('hash', sa.String(length=64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('audit_seals')
