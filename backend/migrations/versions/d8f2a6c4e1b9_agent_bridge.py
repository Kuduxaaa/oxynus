"""agent bridge

Revision ID: d8f2a6c4e1b9
Revises: c4e9a7f2b1d3
Create Date: 2026-11-28 06:22:00.621226

Agent Bridge Phase B (docs/agents/bridge-protocol.md): `agent_conversations`
(vault-scoped, agent or provider participant, pinned, archived, context
sharing, `last_seq` for gapless message numbers, `last_event_id`),
`agent_messages` (unique `(conversation_id, seq)` and
`(conversation_id, sender_key, idempotency_key)`, delivery state),
`agent_tasks` (state machine, leases, attempts, deadline, sensitive
flag), `agent_approvals` (pending / approved / denied / expired),
`agent_events` (AUTOINCREMENT id: the ordered resume cursor; plain
vault, conversation and agent ids) and `workspace_contexts` (last
context per vault). Additive: no existing table changes. The downgrade
drops the six tables with every conversation, task and event.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd8f2a6c4e1b9'
down_revision: Union[str, Sequence[str], None] = 'c4e9a7f2b1d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('agent_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=True),
    sa.Column('conversation_id', sa.Integer(), nullable=True),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('type', sa.String(length=32), nullable=False),
    sa.Column('payload', sa.JSON(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('agent_events', schema=None) as batch_op:
        batch_op.create_index('ix_agent_events_agent', ['agent_id', 'id'], unique=False)
        batch_op.create_index('ix_agent_events_time', ['created_at'], unique=False)

    op.create_table('workspace_contexts',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('window', sa.String(length=64), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('context', sa.JSON(), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('vault_id')
    )
    with op.batch_alter_table('workspace_contexts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_workspace_contexts_id'), ['id'], unique=False)

    op.create_table('agent_conversations',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('provider_id', sa.String(length=64), nullable=True),
    sa.Column('pinned', sa.Boolean(), server_default=sa.text('0'), nullable=False),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('share_context', sa.Boolean(), server_default=sa.text('1'), nullable=False),
    sa.Column('created_by_kind', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('created_by_agent_id', sa.Integer(), nullable=True),
    sa.Column('last_seq', sa.Integer(), server_default='0', nullable=False),
    sa.Column('last_event_id', sa.Integer(), nullable=True),
    sa.Column('last_message_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['created_by_agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('agent_conversations', schema=None) as batch_op:
        batch_op.create_index('ix_agent_conversations_agent', ['agent_id', 'vault_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_agent_conversations_id'), ['id'], unique=False)
        batch_op.create_index('ix_agent_conversations_vault', ['vault_id', 'archived_at', 'last_message_at'], unique=False)

    op.create_table('agent_tasks',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('conversation_id', sa.Integer(), nullable=True),
    sa.Column('requested_by_kind', sa.String(length=8), nullable=False),
    sa.Column('requested_by_agent_id', sa.Integer(), nullable=True),
    sa.Column('assigned_agent_id', sa.Integer(), nullable=True),
    sa.Column('action', sa.String(length=200), nullable=False),
    sa.Column('instructions', sa.Text(), server_default='', nullable=False),
    sa.Column('context_refs', sa.JSON(), nullable=False),
    sa.Column('state', sa.String(length=20), server_default='queued', nullable=False),
    sa.Column('state_reason', sa.String(length=48), nullable=True),
    sa.Column('progress', sa.JSON(), nullable=True),
    sa.Column('result_text', sa.Text(), nullable=True),
    sa.Column('result_refs', sa.JSON(), nullable=False),
    sa.Column('error', sa.JSON(), nullable=True),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('max_attempts', sa.Integer(), server_default='3', nullable=False),
    sa.Column('lease_id', sa.String(length=32), nullable=True),
    sa.Column('lease_expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('deadline_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('sensitive', sa.Boolean(), server_default=sa.text('0'), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancel_requested_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['assigned_agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['conversation_id'], ['agent_conversations.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['requested_by_agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('agent_tasks', schema=None) as batch_op:
        batch_op.create_index('ix_agent_tasks_agent', ['assigned_agent_id', 'state'], unique=False)
        batch_op.create_index(batch_op.f('ix_agent_tasks_id'), ['id'], unique=False)
        batch_op.create_index('ix_agent_tasks_lease', ['state', 'lease_expires_at'], unique=False)
        batch_op.create_index('ix_agent_tasks_vault', ['vault_id', 'state'], unique=False)

    op.create_table('agent_messages',
    sa.Column('conversation_id', sa.Integer(), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('seq', sa.Integer(), nullable=False),
    sa.Column('sender_kind', sa.String(length=8), nullable=False),
    sa.Column('sender_agent_id', sa.Integer(), nullable=True),
    sa.Column('sender_key', sa.String(length=48), nullable=False),
    sa.Column('type', sa.String(length=24), server_default='text', nullable=False),
    sa.Column('content', sa.Text(), server_default='', nullable=False),
    sa.Column('refs', sa.JSON(), nullable=False),
    sa.Column('task_id', sa.Integer(), nullable=True),
    sa.Column('delivery', sa.String(length=12), server_default='queued', nullable=False),
    sa.Column('failed_reason', sa.String(length=64), nullable=True),
    sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('failed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('streaming', sa.Boolean(), server_default=sa.text('0'), nullable=False),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('idempotency_key', sa.String(length=128), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['conversation_id'], ['agent_conversations.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sender_agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['task_id'], ['agent_tasks.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('conversation_id', 'sender_key', 'idempotency_key', name='uq_agent_message_idempotency'),
    sa.UniqueConstraint('conversation_id', 'seq', name='uq_agent_message_seq')
    )
    with op.batch_alter_table('agent_messages', schema=None) as batch_op:
        batch_op.create_index('ix_agent_messages_delivery', ['delivery', 'conversation_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_agent_messages_id'), ['id'], unique=False)

    op.create_table('agent_approvals',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('conversation_id', sa.Integer(), nullable=True),
    sa.Column('task_id', sa.Integer(), nullable=True),
    sa.Column('message_id', sa.Integer(), nullable=True),
    sa.Column('requested_by_agent_id', sa.Integer(), nullable=True),
    sa.Column('operation', sa.String(length=120), nullable=False),
    sa.Column('resources', sa.JSON(), nullable=False),
    sa.Column('grant', sa.String(length=48), nullable=True),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('state', sa.String(length=12), server_default='pending', nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('decided_by', sa.String(length=8), nullable=True),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['conversation_id'], ['agent_conversations.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['message_id'], ['agent_messages.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['requested_by_agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['task_id'], ['agent_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('agent_approvals', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_agent_approvals_id'), ['id'], unique=False)
        batch_op.create_index('ix_agent_approvals_state', ['state', 'expires_at'], unique=False)
        batch_op.create_index('ix_agent_approvals_vault', ['vault_id', 'state'], unique=False)



def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('agent_approvals', schema=None) as batch_op:
        batch_op.drop_index('ix_agent_approvals_vault')
        batch_op.drop_index('ix_agent_approvals_state')
        batch_op.drop_index(batch_op.f('ix_agent_approvals_id'))

    op.drop_table('agent_approvals')
    with op.batch_alter_table('agent_messages', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_agent_messages_id'))
        batch_op.drop_index('ix_agent_messages_delivery')

    op.drop_table('agent_messages')
    with op.batch_alter_table('agent_tasks', schema=None) as batch_op:
        batch_op.drop_index('ix_agent_tasks_vault')
        batch_op.drop_index('ix_agent_tasks_lease')
        batch_op.drop_index(batch_op.f('ix_agent_tasks_id'))
        batch_op.drop_index('ix_agent_tasks_agent')

    op.drop_table('agent_tasks')
    with op.batch_alter_table('agent_conversations', schema=None) as batch_op:
        batch_op.drop_index('ix_agent_conversations_vault')
        batch_op.drop_index(batch_op.f('ix_agent_conversations_id'))
        batch_op.drop_index('ix_agent_conversations_agent')

    op.drop_table('agent_conversations')
    with op.batch_alter_table('workspace_contexts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_workspace_contexts_id'))

    op.drop_table('workspace_contexts')
    with op.batch_alter_table('agent_events', schema=None) as batch_op:
        batch_op.drop_index('ix_agent_events_time')
        batch_op.drop_index('ix_agent_events_agent')

    op.drop_table('agent_events')
