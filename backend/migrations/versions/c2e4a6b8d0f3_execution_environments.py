"""execution environments

Revision ID: c2e4a6b8d0f3
Revises: b1d3f5a7c9e2
Create Date: 2026-12-20 10:00:00

Additive: private execution environments and the environment a scan runs
in (docs/guides/execution-environments.md).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c2e4a6b8d0f3'
down_revision: Union[str, None] = 'b1d3f5a7c9e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())

    if 'execution_environments' not in inspector.get_table_names():
        op.create_table(
            'execution_environments',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('name', sa.String(length=80), nullable=False),
            sa.Column('token_hash', sa.String(length=64), nullable=False),
            sa.Column('token_prefix', sa.String(length=12), nullable=False),
            sa.Column('vault_ids', sa.JSON(), nullable=False),
            sa.Column('networks', sa.JSON(), nullable=False),
            sa.Column('enabled', sa.Boolean(), server_default=sa.true(), nullable=False),
            sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.UniqueConstraint('token_hash'),
        )

    if 'environment_id' not in {column['name'] for column in inspector.get_columns('scans')}:
        with op.batch_alter_table('scans') as batch:
            batch.add_column(sa.Column('environment_id', sa.Integer(), nullable=True))
            batch.create_foreign_key('fk_scans_environment_id', 'execution_environments', ['environment_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('scans') as batch:
        batch.drop_constraint('fk_scans_environment_id', type_='foreignkey')
        batch.drop_column('environment_id')

    op.drop_table('execution_environments')
