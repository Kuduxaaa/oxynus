"""report section revisions

Revision ID: e2b6c4d9f1a7
Revises: d1a5b3c8e2f4
Create Date: 2026-12-01 03:00:00

Additive: a table of earlier section versions (title, body, writer).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e2b6c4d9f1a7'
down_revision: Union[str, None] = 'd1a5b3c8e2f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'report_section_revisions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('report_id', sa.Integer(), sa.ForeignKey('reports.id', ondelete='CASCADE'), nullable=False),
        sa.Column('section_id', sa.Integer(), sa.ForeignKey('report_sections.id', ondelete='CASCADE'), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('actor', sa.String(8), nullable=False, server_default='user'),
        sa.Column('written_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_report_section_revision_section', 'report_section_revisions', ['section_id', 'id'])


def downgrade() -> None:
    op.drop_index('ix_report_section_revision_section', table_name='report_section_revisions')
    op.drop_table('report_section_revisions')
