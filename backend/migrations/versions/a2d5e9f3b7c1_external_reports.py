"""external reports

Revision ID: a2d5e9f3b7c1
Revises: f1c4d8e2a6b9
Create Date: 2026-12-01 11:00:00

Additive: the researcher's reports synced from a platform, and a
finding's link to one.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a2d5e9f3b7c1'
down_revision: Union[str, None] = 'f1c4d8e2a6b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'external_reports',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('account_id', sa.Integer(), sa.ForeignKey('bounty_accounts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('provider', sa.String(24), nullable=False),
        sa.Column('provider_id', sa.String(64), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('state', sa.String(48), nullable=False),
        sa.Column('url', sa.String(500), nullable=False),
        sa.Column('program_handle', sa.String(120), nullable=True),
        sa.Column('severity', sa.String(16), nullable=True),
        sa.Column('reported_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('raw', sa.JSON(), nullable=False),
        sa.Column('synced_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('account_id', 'provider_id', name='uq_external_report'),
    )

    with op.batch_alter_table('findings') as batch:
        batch.add_column(sa.Column('external_report_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_finding_external_report', 'external_reports', ['external_report_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.drop_constraint('fk_finding_external_report', type_='foreignkey')
        batch.drop_column('external_report_id')

    op.drop_table('external_reports')
