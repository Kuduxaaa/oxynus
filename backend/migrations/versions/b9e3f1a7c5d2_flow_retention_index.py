"""flow retention index

Revision ID: b9e3f1a7c5d2
Revises: a7d2c4e6f8b1
Create Date: 2026-11-27 22:00:00.000000

History retention (docs/guides/proxy/capture.md) prunes each vault's flows by
`created_at`; an index on (vault_id, created_at) keeps the age limit and
the storage statistics from scanning a vault's whole history. Additive
only: no data changes.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'b9e3f1a7c5d2'
down_revision: Union[str, Sequence[str], None] = 'a7d2c4e6f8b1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.create_index('ix_flow_vault_created', ['vault_id', 'created_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.drop_index('ix_flow_vault_created')
