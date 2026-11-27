"""flow intercept flags

Revision ID: e7b3d1a90c42
Revises: c41f7d2e9b10
Create Date: 2026-11-27 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e7b3d1a90c42'
down_revision: Union[str, Sequence[str], None] = 'c41f7d2e9b10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.add_column(sa.Column('intercepted', sa.Boolean(), server_default=sa.false(), nullable=False))
        batch_op.add_column(sa.Column('edited', sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.drop_column('edited')
        batch_op.drop_column('intercepted')
