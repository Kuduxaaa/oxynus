"""plugin signatures

Revision ID: f9b1d3e5a7c9
Revises: e8a0c2d4f6b8
Create Date: 2026-12-17 10:00:00

Additive: trusted plugin publishers and who signed each installed plugin
(docs/plugins/signing.md).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f9b1d3e5a7c9'
down_revision: Union[str, None] = 'e8a0c2d4f6b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())

    if 'plugin_publishers' not in inspector.get_table_names():
        op.create_table(
            'plugin_publishers',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('name', sa.String(length=80), nullable=False),
            sa.Column('public_key', sa.String(length=64), nullable=False),
            sa.Column('fingerprint', sa.String(length=16), nullable=False),
            sa.Column('added_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint('fingerprint'),
        )

    existing = {column['name'] for column in inspector.get_columns('plugins')}
    missing = [name for name in ('signed_by', 'signer_key') if name not in existing]

    if missing:
        with op.batch_alter_table('plugins') as batch:
            if 'signed_by' in missing:
                batch.add_column(sa.Column('signed_by', sa.String(length=80), nullable=True))

            if 'signer_key' in missing:
                batch.add_column(sa.Column('signer_key', sa.String(length=16), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('plugins') as batch:
        batch.drop_column('signer_key')
        batch.drop_column('signed_by')

    op.drop_table('plugin_publishers')
