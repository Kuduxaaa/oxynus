"""flow import source

Revision ID: a7d2c4e6f8b1
Revises: f3c9a7e5b2d4
Create Date: 2026-11-27 20:00:00.000000

HAR import (docs/guides/proxy/har.md): flows read from a HAR file carry
`source = IMPORT` and the id of their import in `import_batch`.
PostgreSQL gets the new enum value; SQLite stores the enum as text and
only needs the column type redeclared. The downgrade deletes imported
flows and their annotations, because the old schema cannot represent
them; PostgreSQL cannot drop an enum value, so the value stays unused.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a7d2c4e6f8b1'
down_revision: Union[str, Sequence[str], None] = 'f3c9a7e5b2d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_SOURCE = sa.Enum('PROXY', 'REPLAY', name='flowsource')

NEW_SOURCE = sa.Enum('PROXY', 'REPLAY', 'IMPORT', name='flowsource')


def upgrade() -> None:
    """Upgrade schema."""
    if op.get_bind().dialect.name == 'postgresql':
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE flowsource ADD VALUE IF NOT EXISTS 'IMPORT'")

    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.add_column(sa.Column('import_batch', sa.String(length=32), nullable=True))

        if op.get_bind().dialect.name != 'postgresql':
            batch_op.alter_column('source', existing_type=OLD_SOURCE, type_=NEW_SOURCE, existing_nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    imported = (
        "SELECT id FROM annotations WHERE object_kind = 'FLOW' AND object_id IN "
        "(SELECT id FROM proxy_flows WHERE source = 'IMPORT')"
    )

    op.execute(f'DELETE FROM annotation_tags WHERE annotation_id IN ({imported})')
    op.execute(f'DELETE FROM annotations WHERE id IN ({imported})')
    op.execute("DELETE FROM proxy_flows WHERE source = 'IMPORT'")

    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.drop_column('import_batch')

        if op.get_bind().dialect.name != 'postgresql':
            batch_op.alter_column('source', existing_type=NEW_SOURCE, type_=OLD_SOURCE, existing_nullable=False)
