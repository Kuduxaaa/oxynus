"""engagement rules, authorization decisions and request usage

Revision ID: b8d4f2a6c1e3
Revises: a7c3e9f1d2b4
Create Date: 2026-11-30 10:00:00

Additive: vaults gain `engagement` (null: everything allowed, as before)
and `policy_version`; attacks and scans gain the agent that started
them; two new tables hold gate decisions and daily request counts.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b8d4f2a6c1e3'
down_revision: Union[str, None] = 'a7c3e9f1d2b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('vaults') as batch:
        batch.add_column(sa.Column('engagement', sa.JSON(), nullable=True))
        batch.add_column(sa.Column('policy_version', sa.Integer(), nullable=False, server_default='1'))

    with op.batch_alter_table('attacks') as batch:
        batch.add_column(sa.Column('agent_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_attacks_agent_id', 'agents', ['agent_id'], ['id'], ondelete='SET NULL')

    with op.batch_alter_table('scans') as batch:
        batch.add_column(sa.Column('agent_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_scans_agent_id', 'agents', ['agent_id'], ['id'], ondelete='SET NULL')

    op.create_table(
        'authorization_decisions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('actor', sa.String(8), nullable=False),
        sa.Column('agent_id', sa.Integer(), sa.ForeignKey('agents.id', ondelete='SET NULL'), nullable=True),
        sa.Column('operation', sa.String(16), nullable=False),
        sa.Column('host', sa.String(255), nullable=True),
        sa.Column('policy_version', sa.Integer(), nullable=False),
        sa.Column('outcome', sa.String(8), nullable=False),
        sa.Column('reason', sa.String(32), nullable=True),
        sa.Column('message', sa.String(255), nullable=True),
    )
    op.create_index('ix_authorization_decisions_vault', 'authorization_decisions', ['vault_id', 'id'])

    op.create_table(
        'engagement_usage',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('day', sa.Date(), nullable=False),
        sa.Column('requests', sa.Integer(), nullable=False),
        sa.UniqueConstraint('vault_id', 'day', name='uq_engagement_usage_vault_day'),
    )


def downgrade() -> None:
    op.drop_table('engagement_usage')
    op.drop_index('ix_authorization_decisions_vault', table_name='authorization_decisions')
    op.drop_table('authorization_decisions')

    with op.batch_alter_table('scans') as batch:
        batch.drop_constraint('fk_scans_agent_id', type_='foreignkey')
        batch.drop_column('agent_id')

    with op.batch_alter_table('attacks') as batch:
        batch.drop_constraint('fk_attacks_agent_id', type_='foreignkey')
        batch.drop_column('agent_id')

    with op.batch_alter_table('vaults') as batch:
        batch.drop_column('policy_version')
        batch.drop_column('engagement')
