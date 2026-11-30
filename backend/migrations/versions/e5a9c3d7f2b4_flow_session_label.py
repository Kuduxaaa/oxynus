"""flow session label

Revision ID: e5a9c3d7f2b4
Revises: d4f8b2c6e1a7
Create Date: 2026-11-30 18:00:00

Additive: proxy flows record the session label in effect when they were
captured (the account or role the browser was signed in as).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e5a9c3d7f2b4'
down_revision: Union[str, None] = 'd4f8b2c6e1a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('proxy_flows') as batch:
        batch.add_column(sa.Column('session_label', sa.String(64), nullable=True))

    op.create_index('ix_flow_vault_label', 'proxy_flows', ['vault_id', 'session_label'])


def downgrade() -> None:
    op.drop_index('ix_flow_vault_label', table_name='proxy_flows')

    with op.batch_alter_table('proxy_flows') as batch:
        batch.drop_column('session_label')
