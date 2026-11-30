"""finding evidence requests

Revision ID: b5e9f7a3c2d4
Revises: a4d8e6f2b1c3
Create Date: 2026-12-01 06:00:00

Additive: requests of the HTTP history linked to findings as evidence.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b5e9f7a3c2d4'
down_revision: Union[str, None] = 'a4d8e6f2b1c3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'finding_requests',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('finding_id', sa.Integer(), sa.ForeignKey('findings.id', ondelete='CASCADE'), nullable=False),
        sa.Column('flow_id', sa.Integer(), sa.ForeignKey('proxy_flows.id', ondelete='CASCADE'), nullable=False),
        sa.Column('note', sa.String(200), nullable=True),
        sa.Column('actor', sa.String(8), nullable=False, server_default='user'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('finding_id', 'flow_id', name='uq_finding_request'),
    )
    op.create_index('ix_finding_request_flow', 'finding_requests', ['flow_id'])


def downgrade() -> None:
    op.drop_index('ix_finding_request_flow', table_name='finding_requests')
    op.drop_table('finding_requests')
