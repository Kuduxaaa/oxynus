"""report drafts

Revision ID: e2c8f5b1a7d4
Revises: d1b7e4a9c3f6
Create Date: 2026-12-04 18:00:00

Additive: platform report drafts prepared from findings.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e2c8f5b1a7d4'
down_revision: Union[str, None] = 'd1b7e4a9c3f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if 'report_drafts' in sa.inspect(op.get_bind()).get_table_names():
        return

    op.create_table(
        'report_drafts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('finding_id', sa.Integer(), sa.ForeignKey('findings.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('program_id', sa.Integer(), sa.ForeignKey('bounty_programs.id', ondelete='SET NULL'), nullable=True),
        sa.Column('title', sa.String(length=300), nullable=False),
        sa.Column('asset', sa.String(length=2048), nullable=True),
        sa.Column('weakness', sa.String(length=120), nullable=True),
        sa.Column('severity', sa.String(length=16), nullable=True),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('steps', sa.Text(), nullable=True),
        sa.Column('impact', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=16), server_default='draft', nullable=False),
        sa.Column('handed_off_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_report_drafts_vault_id', 'report_drafts', ['vault_id'])


def downgrade() -> None:
    op.drop_index('ix_report_drafts_vault_id', table_name='report_drafts')
    op.drop_table('report_drafts')
