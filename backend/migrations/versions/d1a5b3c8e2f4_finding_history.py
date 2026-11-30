"""finding history and severity rationale

Revision ID: d1a5b3c8e2f4
Revises: c9f4a2b7d1e3
Create Date: 2026-12-01 02:00:00

Additive: findings gain a severity rationale, and a history table keeps
each change of status, severity, CVSS and rationale.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd1a5b3c8e2f4'
down_revision: Union[str, None] = 'c9f4a2b7d1e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('findings') as batch:
        batch.add_column(sa.Column('severity_rationale', sa.Text(), nullable=True))

    op.create_table(
        'finding_events',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('finding_id', sa.Integer(), sa.ForeignKey('findings.id', ondelete='CASCADE'), nullable=False),
        sa.Column('field', sa.String(24), nullable=False),
        sa.Column('before', sa.String(500), nullable=True),
        sa.Column('after', sa.String(500), nullable=True),
        sa.Column('actor', sa.String(8), nullable=False, server_default='user'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_finding_event_finding', 'finding_events', ['finding_id', 'id'])


def downgrade() -> None:
    op.drop_index('ix_finding_event_finding', table_name='finding_events')
    op.drop_table('finding_events')

    with op.batch_alter_table('findings') as batch:
        batch.drop_column('severity_rationale')
