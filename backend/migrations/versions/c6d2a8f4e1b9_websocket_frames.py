"""websocket frames

Revision ID: c6d2a8f4e1b9
Revises: b9e3f1a7c5d2
Create Date: 2026-11-27 23:30:00.000000

WebSocket capture (docs/guides/proxy/websocket.md): `proxy_flows.kind` marks the
handshake of a WebSocket session ('http' for every existing flow),
`ws_sessions` holds one summary per session and `ws_frames` its messages,
both cascading from the flow. `kind` is a plain string, so no database
enum type is created. Additive only: no existing data changes.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c6d2a8f4e1b9'
down_revision: Union[str, Sequence[str], None] = 'b9e3f1a7c5d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.add_column(sa.Column('kind', sa.String(length=16), server_default='http', nullable=False))

    op.create_table('ws_sessions',
    sa.Column('flow_id', sa.Integer(), nullable=False),
    sa.Column('client_frames', sa.Integer(), server_default='0', nullable=False),
    sa.Column('server_frames', sa.Integer(), server_default='0', nullable=False),
    sa.Column('client_bytes', sa.Integer(), server_default='0', nullable=False),
    sa.Column('server_bytes', sa.Integer(), server_default='0', nullable=False),
    sa.Column('stored_bytes', sa.Integer(), server_default='0', nullable=False),
    sa.Column('dropped_frames', sa.Integer(), server_default='0', nullable=False),
    sa.Column('extensions', sa.String(length=255), nullable=True),
    sa.Column('protocol', sa.String(length=255), nullable=True),
    sa.Column('opened_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('close_code', sa.Integer(), nullable=True),
    sa.Column('close_reason', sa.Text(), nullable=True),
    sa.Column('closed_by', sa.String(length=8), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['flow_id'], ['proxy_flows.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('flow_id')
    )
    with op.batch_alter_table('ws_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ws_sessions_id'), ['id'], unique=False)

    op.create_table('ws_frames',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('flow_id', sa.Integer(), nullable=False),
    sa.Column('seq', sa.Integer(), nullable=False),
    sa.Column('direction', sa.String(length=8), nullable=False),
    sa.Column('opcode', sa.SmallInteger(), nullable=False),
    sa.Column('payload', sa.LargeBinary(), nullable=True),
    sa.Column('size', sa.Integer(), server_default='0', nullable=False),
    sa.Column('wire_size', sa.Integer(), server_default='0', nullable=False),
    sa.Column('truncated', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('masked', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('compressed', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('inflated', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('fragments', sa.Integer(), server_default='1', nullable=False),
    sa.Column('close_code', sa.Integer(), nullable=True),
    sa.Column('close_reason', sa.Text(), nullable=True),
    sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['flow_id'], ['proxy_flows.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('flow_id', 'seq', name='uq_ws_frame_flow_seq')
    )
    with op.batch_alter_table('ws_frames', schema=None) as batch_op:
        batch_op.create_index('ix_ws_frame_flow_direction', ['flow_id', 'direction', 'seq'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('ws_frames', schema=None) as batch_op:
        batch_op.drop_index('ix_ws_frame_flow_direction')

    op.drop_table('ws_frames')
    with op.batch_alter_table('ws_sessions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_ws_sessions_id'))

    op.drop_table('ws_sessions')
    with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
        batch_op.drop_column('kind')
