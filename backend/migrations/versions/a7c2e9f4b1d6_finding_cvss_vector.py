"""finding cvss vector

Revision ID: a7c2e9f4b1d6
Revises: f6b1d4e8a3c5
Create Date: 2026-11-30 22:00:00

Additive: findings record their CVSS vector, its version and whether the
score was computed from it or provided.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a7c2e9f4b1d6'
down_revision: Union[str, None] = 'f6b1d4e8a3c5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.add_column(sa.Column('cvss_vector', sa.String(200), nullable=True))
        batch.add_column(sa.Column('cvss_version', sa.String(4), nullable=True))
        batch.add_column(sa.Column('cvss_source', sa.String(16), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.drop_column('cvss_source')
        batch.drop_column('cvss_version')
        batch.drop_column('cvss_vector')
