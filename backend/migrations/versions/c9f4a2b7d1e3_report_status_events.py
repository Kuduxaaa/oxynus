"""report status events

Revision ID: c9f4a2b7d1e3
Revises: b8e3f1a6c9d2
Create Date: 2026-12-01 01:00:00

Additive: the approval history of reports, one row per move through
review.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c9f4a2b7d1e3'
down_revision: Union[str, None] = 'b8e3f1a6c9d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'report_status_events',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('report_id', sa.Integer(), sa.ForeignKey('reports.id', ondelete='CASCADE'), nullable=False),
        sa.Column('from_status', sa.String(16), nullable=False),
        sa.Column('to_status', sa.String(16), nullable=False),
        sa.Column('actor', sa.String(8), nullable=False, server_default='user'),
        sa.Column('forced', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_report_status_event_report', 'report_status_events', ['report_id', 'id'])


def downgrade() -> None:
    op.drop_index('ix_report_status_event_report', table_name='report_status_events')
    op.drop_table('report_status_events')
