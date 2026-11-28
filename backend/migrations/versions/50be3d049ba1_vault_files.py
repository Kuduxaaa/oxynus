"""vault files

Revision ID: 50be3d049ba1
Revises: e2a7c9f4b6d1
Create Date: 2026-11-28 17:52:30.266404

Vault files, Phase E (docs/files/index.md): `vault_files` (metadata of a
vault's files: folder of the shared note folder tree, name and its
case-folded key, type read from the bytes, size, SHA-256, storage
reference, revision and version, flags and quarantine, provenance,
writer and creator with their agent, archive and trash times, and
`note_id` for Markdown files that are research notes), `file_revisions`
(immutable states of stored contents, content-addressed) and
`file_tags`. Everything cascades from its vault; a note-backed file goes
with its note. Contents live outside the database (FILES_DIR). Additive:
no existing data changes, and existing notes get no file rows (Phase G).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '50be3d049ba1'
down_revision: Union[str, Sequence[str], None] = 'e2a7c9f4b6d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('vault_files',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('folder_id', sa.Integer(), nullable=True),
    sa.Column('note_id', sa.Integer(), nullable=True),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('name_key', sa.String(length=255), nullable=False),
    sa.Column('extension', sa.String(length=32), server_default='', nullable=False),
    sa.Column('mime', sa.String(length=127), nullable=False),
    sa.Column('kind', sa.String(length=16), nullable=False),
    sa.Column('size', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('storage_ref', sa.String(length=96), nullable=True),
    sa.Column('revision', sa.Integer(), server_default='1', nullable=False),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('flags', sa.JSON(), nullable=False),
    sa.Column('quarantined', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('source', sa.String(length=16), server_default='upload', nullable=False),
    sa.Column('origin', sa.String(length=255), nullable=True),
    sa.Column('pinned', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('actor', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('creator', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('creator_agent_id', sa.Integer(), nullable=True),
    sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('trashed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['creator_agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['folder_id'], ['note_folders.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['note_id'], ['research_notes.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('note_id')
    )
    with op.batch_alter_table('vault_files', schema=None) as batch_op:
        batch_op.create_index('ix_vault_file_folder', ['vault_id', 'folder_id', 'name_key'], unique=False)
        batch_op.create_index('ix_vault_file_order', ['vault_id', 'updated_at', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_vault_files_id'), ['id'], unique=False)

    op.create_table('file_revisions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('file_id', sa.Integer(), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('size', sa.BigInteger(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('storage_ref', sa.String(length=96), nullable=False),
    sa.Column('mime', sa.String(length=127), nullable=False),
    sa.Column('message', sa.String(length=200), nullable=True),
    sa.Column('actor', sa.String(length=8), nullable=False),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['file_id'], ['vault_files.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('file_revisions', schema=None) as batch_op:
        batch_op.create_index('ix_file_revision_number', ['file_id', 'number'], unique=True)
        batch_op.create_index('ix_file_revision_ref', ['vault_id', 'storage_ref'], unique=False)

    op.create_table('file_tags',
    sa.Column('file_id', sa.Integer(), nullable=False),
    sa.Column('tag_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['file_id'], ['vault_files.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('file_id', 'tag_id')
    )
    with op.batch_alter_table('file_tags', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_file_tags_tag_id'), ['tag_id'], unique=False)



def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('file_tags', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_file_tags_tag_id'))

    op.drop_table('file_tags')
    with op.batch_alter_table('file_revisions', schema=None) as batch_op:
        batch_op.drop_index('ix_file_revision_ref')
        batch_op.drop_index('ix_file_revision_number')

    op.drop_table('file_revisions')
    with op.batch_alter_table('vault_files', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_vault_files_id'))
        batch_op.drop_index('ix_vault_file_order')
        batch_op.drop_index('ix_vault_file_folder')

    op.drop_table('vault_files')
