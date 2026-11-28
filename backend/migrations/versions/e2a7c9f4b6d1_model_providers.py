"""model providers

Revision ID: e2a7c9f4b6d1
Revises: d8f2a6c4e1b9
Create Date: 2026-11-28 10:55:40.467153

Agent Bridge Phase D (docs/agents/model-providers.md): `ai_providers`
(kind, base URL, remote or local with the authorised host and port,
model, limits, pricing, budgets, last test, its registry agent and
internal grant token), `ai_usage` (tokens as reported, estimated cost),
and `system_configs` (encrypted key/value store, used for provider
credentials). Adds `agent_tokens.purpose` (`pat` | `provider`) and
`auto_approve`, `agent_conversations.model`, `sharing_confirmed_at` and
`allowed_tools`,
`agent_messages.share_sensitive`. Existing rows keep their meaning
(every existing token is a `pat`). The downgrade revokes provider tokens
before dropping `purpose`, so none can turn into a personal access token,
and drops the three tables with every provider, usage row and
credential.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2a7c9f4b6d1'
down_revision: Union[str, Sequence[str], None] = 'd8f2a6c4e1b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('ai_usage',
    sa.Column('provider_id', sa.Integer(), nullable=True),
    sa.Column('conversation_id', sa.Integer(), nullable=True),
    sa.Column('vault_id', sa.Integer(), nullable=True),
    sa.Column('model', sa.String(length=128), nullable=True),
    sa.Column('input_tokens', sa.Integer(), server_default='0', nullable=False),
    sa.Column('output_tokens', sa.Integer(), server_default='0', nullable=False),
    sa.Column('estimated_cost', sa.Float(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('ai_usage', schema=None) as batch_op:
        batch_op.create_index('ix_ai_usage_conversation', ['conversation_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ai_usage_id'), ['id'], unique=False)
        batch_op.create_index('ix_ai_usage_provider', ['provider_id', 'created_at'], unique=False)

    op.create_table('system_configs',
    sa.Column('key', sa.String(length=255), nullable=False),
    sa.Column('value', sa.Text(), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('is_encrypted', sa.Boolean(), nullable=True),
    sa.Column('group', sa.String(length=100), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('system_configs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_system_configs_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_system_configs_key'), ['key'], unique=True)

    op.create_table('ai_providers',
    sa.Column('kind', sa.String(length=32), nullable=False),
    sa.Column('display_name', sa.String(length=120), nullable=False),
    sa.Column('base_url', sa.String(length=500), nullable=False),
    sa.Column('mode', sa.String(length=8), server_default='remote', nullable=False),
    sa.Column('local_host', sa.String(length=255), nullable=True),
    sa.Column('local_port', sa.Integer(), nullable=True),
    sa.Column('model', sa.String(length=128), nullable=True),
    sa.Column('context_limit', sa.Integer(), nullable=True),
    sa.Column('max_output_tokens', sa.Integer(), server_default='2048', nullable=False),
    sa.Column('timeout_seconds', sa.Integer(), server_default='60', nullable=False),
    sa.Column('price_input_per_mtok', sa.Float(), nullable=True),
    sa.Column('price_output_per_mtok', sa.Float(), nullable=True),
    sa.Column('budget_conversation_tokens', sa.Integer(), nullable=True),
    sa.Column('budget_daily_tokens', sa.Integer(), nullable=True),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('1'), nullable=False),
    sa.Column('secret_hint', sa.String(length=8), nullable=True),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('token_id', sa.Integer(), nullable=True),
    sa.Column('last_test_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_test_ok', sa.Boolean(), nullable=True),
    sa.Column('last_test_error', sa.Text(), nullable=True),
    sa.Column('last_test_code', sa.String(length=32), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['token_id'], ['agent_tokens.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('ai_providers', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ai_providers_id'), ['id'], unique=False)

    with op.batch_alter_table('agent_conversations', schema=None) as batch_op:
        batch_op.add_column(sa.Column('model', sa.String(length=128), nullable=True))
        batch_op.add_column(sa.Column('sharing_confirmed_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('allowed_tools', sa.JSON(), nullable=True))

    with op.batch_alter_table('agent_messages', schema=None) as batch_op:
        batch_op.add_column(sa.Column('share_sensitive', sa.Boolean(), server_default=sa.text('0'), nullable=False))

    with op.batch_alter_table('agent_tokens', schema=None) as batch_op:
        batch_op.add_column(sa.Column('purpose', sa.String(length=12), server_default='pat', nullable=False))
        batch_op.add_column(sa.Column('auto_approve', sa.JSON(), server_default='[]', nullable=False))



def downgrade() -> None:
    """Downgrade schema."""
    op.execute("UPDATE agent_tokens SET revoked_at = CURRENT_TIMESTAMP, revoked_reason = 'provider_removed' WHERE purpose = 'provider' AND revoked_at IS NULL")

    with op.batch_alter_table('agent_tokens', schema=None) as batch_op:
        batch_op.drop_column('auto_approve')
        batch_op.drop_column('purpose')

    with op.batch_alter_table('agent_messages', schema=None) as batch_op:
        batch_op.drop_column('share_sensitive')

    with op.batch_alter_table('agent_conversations', schema=None) as batch_op:
        batch_op.drop_column('allowed_tools')
        batch_op.drop_column('sharing_confirmed_at')
        batch_op.drop_column('model')

    with op.batch_alter_table('ai_providers', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_ai_providers_id'))

    op.drop_table('ai_providers')
    with op.batch_alter_table('system_configs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_system_configs_key'))
        batch_op.drop_index(batch_op.f('ix_system_configs_id'))

    op.drop_table('system_configs')
    with op.batch_alter_table('ai_usage', schema=None) as batch_op:
        batch_op.drop_index('ix_ai_usage_provider')
        batch_op.drop_index(batch_op.f('ix_ai_usage_id'))
        batch_op.drop_index('ix_ai_usage_conversation')

    op.drop_table('ai_usage')
