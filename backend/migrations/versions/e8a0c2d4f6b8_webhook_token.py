"""webhook token

Revision ID: e8a0c2d4f6b8
Revises: d7f9b1c3e5a7
Create Date: 2026-12-16 10:00:00

Additive: the encrypted token of webhooks that authenticate with one
(Splunk HTTP Event Collector; docs/guides/webhooks.md, Splunk).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'e8a0c2d4f6b8'
down_revision: Union[str, None] = 'd7f9b1c3e5a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    existing = {column['name'] for column in sa.inspect(op.get_bind()).get_columns('webhooks')}

    if 'auth_token' not in existing:
        with op.batch_alter_table('webhooks') as batch:
            batch.add_column(sa.Column('auth_token', sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('webhooks') as batch:
        batch.drop_column('auth_token')
