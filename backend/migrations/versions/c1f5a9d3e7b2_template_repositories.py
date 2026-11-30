"""template repositories

Revision ID: c1f5a9d3e7b2
Revises: b9e3f7a1c5d8
Create Date: 2026-12-02 10:00:00

Additive: pinned HTTPS bundles of YAML signatures with reviewed updates.
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c1f5a9d3e7b2'
down_revision: Union[str, None] = 'b9e3f7a1c5d8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'template_repositories',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(120), nullable=False, unique=True),
        sa.Column('url', sa.String(1000), nullable=False),
        sa.Column('pinned_version', sa.String(50), nullable=True),
        sa.Column('pinned_sha256', sa.String(64), nullable=True),
        sa.Column('installed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(16), nullable=False, server_default='new'),
        sa.Column('message', sa.String(300), nullable=True),
        sa.Column('pending', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('template_repositories')
