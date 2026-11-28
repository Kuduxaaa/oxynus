"""agent identity

Revision ID: c4e9a7f2b1d3
Revises: b7e5c3a9d2f8
Create Date: 2026-11-28 05:14:39.518532

Agent Bridge Phase A (docs/agents/authentication.md): `agent_tokens`
(lookup and keyed digest only, grants as JSON, expiry, last use,
revocation, rotation link), `agent_token_vaults` (permitted vaults,
cascading from the token and from the vault), `agents` (one client per
token and client name, declared capabilities, status) and `agent_audit`
(who, where, what, outcome; plain vault id so the trail survives a
deleted vault). Additive: no existing table changes. The downgrade drops
the four tables, and with them every token, so MCP clients need new
tokens after upgrading again.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4e9a7f2b1d3'
down_revision: Union[str, Sequence[str], None] = 'b7e5c3a9d2f8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('agent_tokens',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('lookup', sa.String(length=12), nullable=False),
    sa.Column('digest', sa.String(length=64), nullable=False),
    sa.Column('grants', sa.JSON(), nullable=False),
    sa.Column('all_vaults', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_used_ip', sa.String(length=64), nullable=True),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('revoked_reason', sa.String(length=32), nullable=True),
    sa.Column('rotated_from_id', sa.Integer(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['rotated_from_id'], ['agent_tokens.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('agent_tokens', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_agent_tokens_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_agent_tokens_lookup'), ['lookup'], unique=True)

    op.create_table('agent_token_vaults',
    sa.Column('token_id', sa.Integer(), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['token_id'], ['agent_tokens.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('token_id', 'vault_id')
    )
    op.create_table('agents',
    sa.Column('public_id', sa.String(length=24), nullable=False),
    sa.Column('token_id', sa.Integer(), nullable=False),
    sa.Column('client_key', sa.String(length=160), server_default='', nullable=False),
    sa.Column('display_name', sa.String(length=120), nullable=False),
    sa.Column('implementation', sa.String(length=160), nullable=True),
    sa.Column('implementation_version', sa.String(length=64), nullable=True),
    sa.Column('connection_type', sa.String(length=16), server_default='mcp', nullable=False),
    sa.Column('protocol_version', sa.String(length=32), nullable=True),
    sa.Column('declared_capabilities', sa.JSON(), nullable=False),
    sa.Column('status', sa.String(length=16), server_default='disconnected', nullable=False),
    sa.Column('first_seen_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_ip', sa.String(length=64), nullable=True),
    sa.Column('disconnected_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('consecutive_failures', sa.Integer(), server_default='0', nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['token_id'], ['agent_tokens.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('public_id'),
    sa.UniqueConstraint('token_id', 'client_key', name='uq_agent_token_client')
    )
    with op.batch_alter_table('agents', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_agents_id'), ['id'], unique=False)

    op.create_table('agent_audit',
    sa.Column('actor', sa.String(length=8), nullable=False),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('token_id', sa.Integer(), nullable=True),
    sa.Column('vault_id', sa.Integer(), nullable=True),
    sa.Column('transport', sa.String(length=16), server_default='mcp', nullable=False),
    sa.Column('operation', sa.String(length=64), nullable=False),
    sa.Column('resource', sa.String(length=24), nullable=True),
    sa.Column('action', sa.String(length=16), nullable=True),
    sa.Column('outcome', sa.String(length=8), nullable=False),
    sa.Column('error_code', sa.String(length=48), nullable=True),
    sa.Column('object_refs', sa.JSON(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['token_id'], ['agent_tokens.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('agent_audit', schema=None) as batch_op:
        batch_op.create_index('ix_agent_audit_agent', ['agent_id', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_agent_audit_id'), ['id'], unique=False)
        batch_op.create_index('ix_agent_audit_time', ['created_at', 'id'], unique=False)
        batch_op.create_index('ix_agent_audit_vault', ['vault_id', 'id'], unique=False)



def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('agent_audit', schema=None) as batch_op:
        batch_op.drop_index('ix_agent_audit_vault')
        batch_op.drop_index('ix_agent_audit_time')
        batch_op.drop_index(batch_op.f('ix_agent_audit_id'))
        batch_op.drop_index('ix_agent_audit_agent')

    op.drop_table('agent_audit')
    with op.batch_alter_table('agents', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_agents_id'))

    op.drop_table('agents')
    op.drop_table('agent_token_vaults')
    with op.batch_alter_table('agent_tokens', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_agent_tokens_lookup'))
        batch_op.drop_index(batch_op.f('ix_agent_tokens_id'))

    op.drop_table('agent_tokens')
