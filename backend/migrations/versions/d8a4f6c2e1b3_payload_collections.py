"""payload collections

Revision ID: d8a4f6c2e1b3
Revises: b5c8e2f41d07
Create Date: 2026-11-27 11:26:14.073398

Payload collections (global or vault-owned) and their ordered items.
The actor enum is shared by both tables; PostgreSQL creates its type with
the first table only, and the downgrade drops the enum types again.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'd8a4f6c2e1b3'
down_revision: Union[str, Sequence[str], None] = 'b5c8e2f41d07'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ENUM_TYPES = ('payloadsource', 'payloadactor', 'collectionorigin')


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('payload_collections',
    sa.Column('uid', sa.String(length=32), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=True),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('category', sa.String(length=48), nullable=True),
    sa.Column('tags', sa.JSON(), nullable=False),
    sa.Column('origin', sa.Enum('MANUAL', 'DUPLICATE', name='collectionorigin'), nullable=False),
    sa.Column('source_ref', sa.String(length=255), nullable=True),
    sa.Column('actor', sa.Enum('USER', 'AGENT', name='payloadactor'), nullable=False),
    sa.Column('item_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('total_bytes', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('uid')
    )
    with op.batch_alter_table('payload_collections', schema=None) as batch_op:
        batch_op.create_index('ix_payload_collection_vault_name', ['vault_id', 'name'], unique=False)
        batch_op.create_index(batch_op.f('ix_payload_collections_category'), ['category'], unique=False)
        batch_op.create_index(batch_op.f('ix_payload_collections_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_payload_collections_vault_id'), ['vault_id'], unique=False)

    op.create_table('payload_items',
    sa.Column('collection_id', sa.Integer(), nullable=False),
    sa.Column('position', sa.BigInteger(), nullable=False),
    sa.Column('value', sa.Text(), nullable=False),
    sa.Column('size', sa.Integer(), nullable=False),
    sa.Column('source', sa.Enum('MANUAL', 'CLIPBOARD', 'IMPORT', 'FLOW', name='payloadsource'), nullable=False),
    sa.Column('source_ref', sa.String(length=255), nullable=True),
    sa.Column('source_vault_id', sa.Integer(), nullable=True),
    sa.Column('source_flow_id', sa.Integer(), nullable=True),
    sa.Column('source_part', sa.String(length=32), nullable=True),
    sa.Column('actor', sa.Enum('USER', 'AGENT', name='payloadactor').with_variant(postgresql.ENUM('USER', 'AGENT', name='payloadactor', create_type=False), 'postgresql'), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['collection_id'], ['payload_collections.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('payload_items', schema=None) as batch_op:
        batch_op.create_index('ix_payload_item_collection_position', ['collection_id', 'position', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_payload_items_id'), ['id'], unique=False)



def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('payload_items', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_payload_items_id'))
        batch_op.drop_index('ix_payload_item_collection_position')

    op.drop_table('payload_items')
    with op.batch_alter_table('payload_collections', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_payload_collections_vault_id'))
        batch_op.drop_index(batch_op.f('ix_payload_collections_id'))
        batch_op.drop_index(batch_op.f('ix_payload_collections_category'))
        batch_op.drop_index('ix_payload_collection_vault_name')

    op.drop_table('payload_collections')

    for name in ENUM_TYPES:
        sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)

    # PostgreSQL keeps enum types after their tables are dropped; remove
    # them so upgrading again can create them (SQLite has no such types).
    if op.get_bind().dialect.name == 'postgresql':
        for type_name in ('collectionorigin', 'payloadactor', 'payloadsource'):
            op.execute(sa.text(f'DROP TYPE IF EXISTS {type_name}'))
