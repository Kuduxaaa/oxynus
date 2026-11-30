"""evidence provenance

Revision ID: c6f1a8b4d3e5
Revises: b5e9f7a3c2d4
Create Date: 2026-12-01 07:00:00

Additive: the application version that recorded a finding, attached a
file or linked a request, and the SHA-256 of a linked request.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c6f1a8b4d3e5'
down_revision: Union[str, None] = 'b5e9f7a3c2d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.add_column(sa.Column('app_version', sa.String(16), nullable=True))

    with op.batch_alter_table('file_attachments') as batch:
        batch.add_column(sa.Column('app_version', sa.String(16), nullable=True))

    with op.batch_alter_table('finding_requests') as batch:
        batch.add_column(sa.Column('sha256', sa.String(64), nullable=True))
        batch.add_column(sa.Column('app_version', sa.String(16), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('finding_requests') as batch:
        batch.drop_column('app_version')
        batch.drop_column('sha256')

    with op.batch_alter_table('file_attachments') as batch:
        batch.drop_column('app_version')

    with op.batch_alter_table('findings') as batch:
        batch.drop_column('app_version')
