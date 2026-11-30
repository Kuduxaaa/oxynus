"""signature revisions

Revision ID: c4f7a2b5d9e3
Revises: b3e6f1a4c8d2
Create Date: 2026-12-01 13:00:00

Additive: earlier templates of signatures with version, checksum and
origin.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c4f7a2b5d9e3'
down_revision: Union[str, None] = 'b3e6f1a4c8d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'signature_revisions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('signature_pk', sa.Integer(), sa.ForeignKey('signatures.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version', sa.String(50), nullable=True),
        sa.Column('template', sa.Text(), nullable=False),
        sa.Column('checksum', sa.String(64), nullable=False),
        sa.Column('source', sa.String(16), nullable=False, server_default='user'),
        sa.Column('actor', sa.String(8), nullable=False, server_default='user'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_signature_revision_signature', 'signature_revisions', ['signature_pk', 'id'])


def downgrade() -> None:
    op.drop_index('ix_signature_revision_signature', table_name='signature_revisions')
    op.drop_table('signature_revisions')
