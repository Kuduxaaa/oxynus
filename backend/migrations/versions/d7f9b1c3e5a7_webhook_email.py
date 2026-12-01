"""webhook email

Revision ID: d7f9b1c3e5a7
Revises: c6e8a0b2d4f6
Create Date: 2026-12-15 10:00:00

Additive: webhooks that send email through an SMTP server
(docs/guides/webhooks.md, Email).
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'd7f9b1c3e5a7'
down_revision: Union[str, None] = 'c6e8a0b2d4f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = (
    ('email_to', sa.JSON()),
    ('smtp_username', sa.String(length=200)),
    ('smtp_password', sa.Text()),
)


def upgrade() -> None:
    existing = {column['name'] for column in sa.inspect(op.get_bind()).get_columns('webhooks')}
    missing = [(name, kind) for name, kind in COLUMNS if name not in existing]

    if missing:
        with op.batch_alter_table('webhooks') as batch:
            for name, kind in missing:
                batch.add_column(sa.Column(name, kind, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('webhooks') as batch:
        for name, _ in reversed(COLUMNS):
            batch.drop_column(name)
