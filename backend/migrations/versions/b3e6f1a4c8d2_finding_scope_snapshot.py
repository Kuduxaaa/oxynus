"""finding scope snapshot

Revision ID: b3e6f1a4c8d2
Revises: a2d5e9f3b7c1
Create Date: 2026-12-01 12:00:00

Additive: the vault scope in effect when a finding was recorded (policy
version and rules) and whether its URL was in scope then.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b3e6f1a4c8d2'
down_revision: Union[str, None] = 'a2d5e9f3b7c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.add_column(sa.Column('scope_version', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('scope_rules', sa.JSON(), nullable=True))
        batch.add_column(sa.Column('scope_in', sa.Boolean(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.drop_column('scope_in')
        batch.drop_column('scope_rules')
        batch.drop_column('scope_version')
