"""comparisons

Revision ID: a4d7e2c9f1b6
Revises: c8e2f4a6b9d1
Create Date: 2026-11-28 18:00:00.000000

Comparer (docs/guides/comparer.md): `comparisons`, cascading from their vault.
The two flow ids carry no foreign key, like note references, so deleting
or pruning history never touches a comparison; each side keeps a small
JSON reference of the flow it was given. Additive: no existing data
changes.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a4d7e2c9f1b6'
down_revision: Union[str, Sequence[str], None] = 'c8e2f4a6b9d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('comparisons',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=True),
    sa.Column('saved', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('pinned', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('left_flow_id', sa.Integer(), nullable=True),
    sa.Column('right_flow_id', sa.Integer(), nullable=True),
    sa.Column('left_ref', sa.JSON(), nullable=True),
    sa.Column('right_ref', sa.JSON(), nullable=True),
    sa.Column('options', sa.JSON(), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('actor', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('comparisons', schema=None) as batch_op:
        batch_op.create_index('ix_comparison_vault', ['vault_id', 'saved', 'pinned', 'updated_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_comparisons_id'), ['id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('comparisons', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_comparisons_id'))
        batch_op.drop_index('ix_comparison_vault')

    op.drop_table('comparisons')
