"""session profiles

Revision ID: f6b1d4e8a3c5
Revises: e5a9c3d7f2b4
Create Date: 2026-11-30 20:00:00

Additive: per-vault session profiles (test identities with encrypted
headers and cookies) and the profile a Repeater tab sends with.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'f6b1d4e8a3c5'
down_revision: Union[str, None] = 'e5a9c3d7f2b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'session_profiles',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(80), nullable=False),
        sa.Column('role', sa.String(64), nullable=True),
        sa.Column('description', sa.String(500), nullable=True),
        sa.Column('secrets', sa.Text(), nullable=False),
        sa.Column('check', sa.JSON(), nullable=True),
        sa.Column('health', sa.String(16), nullable=False, server_default='unknown'),
        sa.Column('health_note', sa.String(500), nullable=True),
        sa.Column('health_checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('vault_id', 'name', name='uq_session_profiles_vault_name'),
    )
    op.create_index('ix_session_profiles_vault_id', 'session_profiles', ['vault_id'])

    with op.batch_alter_table('repeater_tabs') as batch:
        batch.add_column(sa.Column('session_profile_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_repeater_tabs_session_profile', 'session_profiles', ['session_profile_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('repeater_tabs') as batch:
        batch.drop_constraint('fk_repeater_tabs_session_profile', type_='foreignkey')
        batch.drop_column('session_profile_id')

    op.drop_index('ix_session_profiles_vault_id', table_name='session_profiles')
    op.drop_table('session_profiles')
