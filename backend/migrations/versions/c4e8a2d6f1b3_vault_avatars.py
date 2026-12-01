"""vault avatars

Revision ID: c4e8a2d6f1b3
Revises: b3d7e1f9a2c4
Create Date: 2026-12-08 10:00:00

Additive: a vault's colour and picture version, and its picture.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c4e8a2d6f1b3'
down_revision: Union[str, None] = 'b3d7e1f9a2c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column['name'] for column in inspector.get_columns('vaults')}
    missing = [column for column in (sa.Column('avatar_color', sa.String(7), nullable=True), sa.Column('avatar_version', sa.Integer(), nullable=True)) if column.name not in columns]

    if missing:
        with op.batch_alter_table('vaults') as batch:
            for column in missing:
                batch.add_column(column)

    if 'vault_avatars' not in inspector.get_table_names():
        op.create_table(
            'vault_avatars',
            sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), primary_key=True),
            sa.Column('data', sa.LargeBinary(), nullable=False),
            sa.Column('mime', sa.String(32), nullable=False),
            sa.Column('source', sa.String(16), nullable=False, server_default='upload'),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    op.drop_table('vault_avatars')

    with op.batch_alter_table('vaults') as batch:
        batch.drop_column('avatar_version')
        batch.drop_column('avatar_color')
