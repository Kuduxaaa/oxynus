"""skills engine

Revision ID: ce9c93cf6e6c
Revises: 50be3d049ba1
Create Date: 2026-11-28 18:25:04.134578

Skills Engine, phase 1 (docs/design/skills-engine.md): `skills` (id per
scope: built-in, global or a vault's own, the current version number and
the user's switch), `skill_versions` (immutable content and metadata,
scanner flags, checksum, author), `skill_vault_settings` (a library skill
switched for one vault) and `skill_usage` (the skill parts a
conversation received, with their tokens). Vault skills, switches and
usage cascade from their vault; usage keeps the skill id and version when
a skill is deleted. Built-in skills are synced from app/skills/builtin at
startup, not here.

The new `skills.read` grant is added to every existing token that can
read notes (every preset can), so tokens keep matching their preset; the
downgrade removes it again.
"""
import json

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


def update_grants(add: bool) -> None:
    """Add or remove `skills.read` on existing tokens."""
    connection = op.get_bind()
    rows = connection.execute(sa.text('SELECT id, grants FROM agent_tokens')).fetchall()

    for token_id, raw in rows:
        grants = json.loads(raw) if isinstance(raw, str) else dict(raw or {})

        if add and 'read' in grants.get('notes', []) and 'skills' not in grants:
            grants['skills'] = ['read']

        elif not add and 'skills' in grants:
            grants.pop('skills')

        else:
            continue

        connection.execute(sa.text('UPDATE agent_tokens SET grants = :grants WHERE id = :id'), {'grants': json.dumps(grants), 'id': token_id})


# revision identifiers, used by Alembic.
revision: str = 'ce9c93cf6e6c'
down_revision: Union[str, Sequence[str], None] = '50be3d049ba1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('skills',
    sa.Column('slug', sa.String(length=64), nullable=False),
    sa.Column('scope', sa.String(length=8), nullable=False),
    sa.Column('scope_key', sa.String(length=24), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=True),
    sa.Column('current_number', sa.Integer(), server_default='1', nullable=False),
    sa.Column('enabled', sa.Boolean(), server_default=sa.text('1'), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('scope_key', 'slug', name='uq_skill_scope_slug')
    )
    with op.batch_alter_table('skills', schema=None) as batch_op:
        batch_op.create_index('ix_skill_vault', ['vault_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_skills_id'), ['id'], unique=False)

    op.create_table('skill_vault_settings',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('skill_id', sa.Integer(), nullable=False),
    sa.Column('enabled', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['skill_id'], ['skills.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('vault_id', 'skill_id')
    )
    op.create_table('skill_versions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('skill_id', sa.Integer(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('version', sa.String(length=48), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('summary', sa.String(length=200), nullable=False),
    sa.Column('category', sa.String(length=40), nullable=False),
    sa.Column('instructions', sa.Text(), nullable=False),
    sa.Column('sections', sa.JSON(), nullable=False),
    sa.Column('checklist', sa.JSON(), nullable=False),
    sa.Column('references', sa.JSON(), nullable=False),
    sa.Column('applies_to', sa.JSON(), nullable=False),
    sa.Column('requires_context', sa.JSON(), nullable=False),
    sa.Column('requires_grants', sa.JSON(), nullable=False),
    sa.Column('compatible_with', sa.JSON(), nullable=False),
    sa.Column('depends_on', sa.JSON(), nullable=False),
    sa.Column('config', sa.JSON(), nullable=False),
    sa.Column('provenance', sa.JSON(), nullable=False),
    sa.Column('flags', sa.JSON(), nullable=False),
    sa.Column('size', sa.Integer(), nullable=False),
    sa.Column('checksum', sa.String(length=64), nullable=False),
    sa.Column('author', sa.String(length=120), nullable=False),
    sa.Column('actor', sa.String(length=8), nullable=False),
    sa.Column('restored_from', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['skill_id'], ['skills.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('skill_id', 'number', name='uq_skill_version_number')
    )
    op.create_table('skill_usage',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('conversation_id', sa.Integer(), nullable=False),
    sa.Column('skill_id', sa.Integer(), nullable=True),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('slug', sa.String(length=64), nullable=False),
    sa.Column('scope', sa.String(length=8), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('version', sa.String(length=48), nullable=False),
    sa.Column('part', sa.String(length=96), nullable=False),
    sa.Column('tokens', sa.Integer(), nullable=False),
    sa.Column('actor', sa.String(length=8), nullable=False),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['conversation_id'], ['agent_conversations.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['skill_id'], ['skills.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('skill_usage', schema=None) as batch_op:
        batch_op.create_index('ix_skill_usage_conversation', ['conversation_id', 'id'], unique=False)

    update_grants(True)


def downgrade() -> None:
    """Downgrade schema."""
    update_grants(False)

    with op.batch_alter_table('skill_usage', schema=None) as batch_op:
        batch_op.drop_index('ix_skill_usage_conversation')

    op.drop_table('skill_usage')
    op.drop_table('skill_versions')
    op.drop_table('skill_vault_settings')
    with op.batch_alter_table('skills', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_skills_id'))
        batch_op.drop_index('ix_skill_vault')

    op.drop_table('skills')
