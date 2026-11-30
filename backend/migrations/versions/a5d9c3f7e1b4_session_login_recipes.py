"""session login recipes

Revision ID: a5d9c3f7e1b4
Revises: f4c8d2a6b9e3
Create Date: 2026-12-03 10:00:00

Additive: a login recipe per session profile and when it last ran.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a5d9c3f7e1b4'
down_revision: Union[str, None] = 'f4c8d2a6b9e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('session_profiles') as batch:
        batch.add_column(sa.Column('login', sa.JSON(), nullable=True))
        batch.add_column(sa.Column('login_ran_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('session_profiles') as batch:
        batch.drop_column('login_ran_at')
        batch.drop_column('login')
