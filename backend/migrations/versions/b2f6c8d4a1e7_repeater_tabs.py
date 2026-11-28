"""repeater tabs

Revision ID: b2f6c8d4a1e7
Revises: e4b7d1a9c3f6
Create Date: 2026-11-28 12:00:00.000000

Persistent Repeater (docs/guides/repeater.md): `repeater_tabs` per vault and
`repeater_sends` per tab, both cascading from their owner. The source
flow of a tab and the flow a send recorded are foreign keys with ON
DELETE SET NULL, so deleting or pruning history keeps tabs and sends.
Status and actor are plain strings, so no database enum types are
created. Additive: no existing data changes.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2f6c8d4a1e7'
down_revision: Union[str, Sequence[str], None] = 'e4b7d1a9c3f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('repeater_tabs',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=True),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('source_flow_id', sa.Integer(), nullable=True),
    sa.Column('actor', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('raw', sa.Text(), nullable=False),
    sa.Column('scheme', sa.String(length=8), server_default='https', nullable=False),
    sa.Column('host', sa.String(length=255), nullable=True),
    sa.Column('port', sa.Integer(), nullable=True),
    sa.Column('follow_redirects', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('timeout', sa.Integer(), server_default='30', nullable=False),
    sa.Column('update_content_length', sa.Boolean(), server_default=sa.true(), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['source_flow_id'], ['proxy_flows.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('repeater_tabs', schema=None) as batch_op:
        batch_op.create_index('ix_repeater_tab_order', ['vault_id', 'closed_at', 'position'], unique=False)
        batch_op.create_index('ix_repeater_tab_source', ['source_flow_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_repeater_tabs_id'), ['id'], unique=False)

    op.create_table('repeater_sends',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tab_id', sa.Integer(), nullable=False),
    sa.Column('flow_id', sa.Integer(), nullable=True),
    sa.Column('status', sa.String(length=16), nullable=False),
    sa.Column('actor', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('method', sa.String(length=16), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('raw', sa.Text(), nullable=False),
    sa.Column('scheme', sa.String(length=8), nullable=False),
    sa.Column('host', sa.String(length=255), nullable=True),
    sa.Column('port', sa.Integer(), nullable=True),
    sa.Column('options', sa.JSON(), nullable=False),
    sa.Column('status_code', sa.Integer(), nullable=True),
    sa.Column('response_size', sa.Integer(), nullable=True),
    sa.Column('duration_ms', sa.Integer(), server_default='0', nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('sent_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['flow_id'], ['proxy_flows.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tab_id'], ['repeater_tabs.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('repeater_sends', schema=None) as batch_op:
        batch_op.create_index('ix_repeater_send_flow', ['flow_id'], unique=False)
        batch_op.create_index('ix_repeater_send_tab', ['tab_id', 'id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('repeater_sends', schema=None) as batch_op:
        batch_op.drop_index('ix_repeater_send_tab')
        batch_op.drop_index('ix_repeater_send_flow')

    op.drop_table('repeater_sends')
    with op.batch_alter_table('repeater_tabs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_repeater_tabs_id'))
        batch_op.drop_index('ix_repeater_tab_source')
        batch_op.drop_index('ix_repeater_tab_order')

    op.drop_table('repeater_tabs')
