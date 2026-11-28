"""research notes

Revision ID: d5a9c3e7f1b4
Revises: b2f6c8d4a1e7
Create Date: 2026-11-28 18:00:00.000000

Research notebook (docs/guides/notes.md): `note_folders`, `research_notes`,
`note_revisions`, `note_links` and `note_tags`, all cascading from their
vault or note. References hold only a kind and an object id (no foreign
key), so deleting an object never touches a note. The initial schema's
unused `notes` table is left as it is. Template and actor are plain
strings, so no database enum types are created. Additive: no existing
data changes.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd5a9c3e7f1b4'
down_revision: Union[str, Sequence[str], None] = 'b2f6c8d4a1e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('note_folders',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('parent_id', sa.Integer(), nullable=True),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['parent_id'], ['note_folders.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('note_folders', schema=None) as batch_op:
        batch_op.create_index('ix_note_folder_vault', ['vault_id', 'parent_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_note_folders_id'), ['id'], unique=False)

    op.create_table('research_notes',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('folder_id', sa.Integer(), nullable=True),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('size', sa.Integer(), server_default='0', nullable=False),
    sa.Column('tasks_total', sa.Integer(), server_default='0', nullable=False),
    sa.Column('tasks_done', sa.Integer(), server_default='0', nullable=False),
    sa.Column('pinned', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('template', sa.String(length=16), nullable=True),
    sa.Column('actor', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['folder_id'], ['note_folders.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('research_notes', schema=None) as batch_op:
        batch_op.create_index('ix_research_note_folder', ['folder_id'], unique=False)
        batch_op.create_index('ix_research_note_order', ['vault_id', 'updated_at', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_research_notes_id'), ['id'], unique=False)

    op.create_table('note_revisions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('note_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('size', sa.Integer(), nullable=False),
    sa.Column('actor', sa.String(length=8), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['note_id'], ['research_notes.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('note_revisions', schema=None) as batch_op:
        batch_op.create_index('ix_note_revision_note', ['note_id', 'id'], unique=False)

    op.create_table('note_links',
    sa.Column('note_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=16), nullable=False),
    sa.Column('object_id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['note_id'], ['research_notes.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('note_id', 'kind', 'object_id')
    )
    with op.batch_alter_table('note_links', schema=None) as batch_op:
        batch_op.create_index('ix_note_link_object', ['vault_id', 'kind', 'object_id'], unique=False)

    op.create_table('note_tags',
    sa.Column('note_id', sa.Integer(), nullable=False),
    sa.Column('tag_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['note_id'], ['research_notes.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('note_id', 'tag_id')
    )
    with op.batch_alter_table('note_tags', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_note_tags_tag_id'), ['tag_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('note_tags', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_note_tags_tag_id'))

    op.drop_table('note_tags')
    with op.batch_alter_table('note_links', schema=None) as batch_op:
        batch_op.drop_index('ix_note_link_object')

    op.drop_table('note_links')
    with op.batch_alter_table('note_revisions', schema=None) as batch_op:
        batch_op.drop_index('ix_note_revision_note')

    op.drop_table('note_revisions')
    with op.batch_alter_table('research_notes', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_research_notes_id'))
        batch_op.drop_index('ix_research_note_order')
        batch_op.drop_index('ix_research_note_folder')

    op.drop_table('research_notes')
    with op.batch_alter_table('note_folders', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_note_folders_id'))
        batch_op.drop_index('ix_note_folder_vault')

    op.drop_table('note_folders')
