"""research workflows

Revision ID: b3d7e1f9a2c4
Revises: a9e4c2f6d8b1
Create Date: 2026-12-07 10:00:00

Additive: governed workflows of a vault, their versions and their runs.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b3d7e1f9a2c4'
down_revision: Union[str, None] = 'a9e4c2f6d8b1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    tables = set(sa.inspect(op.get_bind()).get_table_names())

    if 'research_workflows' not in tables:
        op.create_table(
            'research_workflows',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
            sa.Column('name', sa.String(120), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('steps', sa.JSON(), nullable=False),
            sa.Column('triggers', sa.JSON(), nullable=False),
            sa.Column('template', sa.String(60), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_research_workflow_vault', 'research_workflows', ['vault_id'])

    if 'workflow_versions' not in tables:
        op.create_table(
            'workflow_versions',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('workflow_id', sa.Integer(), sa.ForeignKey('research_workflows.id', ondelete='CASCADE'), nullable=False),
            sa.Column('version', sa.Integer(), nullable=False),
            sa.Column('steps', sa.JSON(), nullable=False),
            sa.Column('triggers', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint('workflow_id', 'version', name='uq_workflow_version'),
        )

    if 'workflow_runs' not in tables:
        op.create_table(
            'workflow_runs',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('workflow_id', sa.Integer(), sa.ForeignKey('research_workflows.id', ondelete='CASCADE'), nullable=False),
            sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
            sa.Column('version', sa.Integer(), nullable=False),
            sa.Column('trigger', sa.String(16), nullable=False),
            sa.Column('trigger_key', sa.String(200), nullable=True),
            sa.Column('dry_run', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('status', sa.String(20), nullable=False, server_default='queued'),
            sa.Column('state', sa.JSON(), nullable=False),
            sa.Column('log', sa.JSON(), nullable=False),
            sa.Column('error', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint('workflow_id', 'trigger_key', name='uq_workflow_run_trigger'),
        )
        op.create_index('ix_workflow_run_workflow', 'workflow_runs', ['workflow_id', 'id'])


def downgrade() -> None:
    op.drop_index('ix_workflow_run_workflow', table_name='workflow_runs')
    op.drop_table('workflow_runs')
    op.drop_table('workflow_versions')
    op.drop_index('ix_research_workflow_vault', table_name='research_workflows')
    op.drop_table('research_workflows')
