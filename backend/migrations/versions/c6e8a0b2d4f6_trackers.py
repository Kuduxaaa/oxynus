"""trackers

Revision ID: c6e8a0b2d4f6
Revises: b5d7f9a1c3e5
Create Date: 2026-12-14 10:00:00

Additive: issue trackers and the tickets made from findings
(docs/guides/trackers.md).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c6e8a0b2d4f6'
down_revision: Union[str, None] = 'b5d7f9a1c3e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    tables = sa.inspect(op.get_bind()).get_table_names()

    if 'trackers' not in tables:
        op.create_table(
            'trackers',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('name', sa.String(length=80), nullable=False),
            sa.Column('kind', sa.String(length=10), nullable=False),
            sa.Column('base_url', sa.String(length=500), nullable=False),
            sa.Column('mode', sa.String(length=8), server_default='remote', nullable=False),
            sa.Column('host', sa.String(length=255), nullable=True),
            sa.Column('port', sa.Integer(), nullable=True),
            sa.Column('project', sa.String(length=200), nullable=False),
            sa.Column('account', sa.String(length=200), nullable=True),
            sa.Column('issue_type', sa.String(length=60), nullable=True),
            sa.Column('labels', sa.String(length=300), nullable=True),
            sa.Column('token', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if 'finding_tickets' not in tables:
        op.create_table(
            'finding_tickets',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('finding_id', sa.Integer(), nullable=False),
            sa.Column('tracker_id', sa.Integer(), nullable=True),
            sa.Column('tracker_kind', sa.String(length=10), nullable=False),
            sa.Column('key', sa.String(length=60), nullable=False),
            sa.Column('url', sa.String(length=500), nullable=False),
            sa.Column('closed', sa.Boolean(), nullable=False),
            sa.Column('synced_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(['finding_id'], ['findings.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['tracker_id'], ['trackers.id'], ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_finding_ticket_finding', 'finding_tickets', ['finding_id'])


def downgrade() -> None:
    op.drop_index('ix_finding_ticket_finding', table_name='finding_tickets')
    op.drop_table('finding_tickets')
    op.drop_table('trackers')
