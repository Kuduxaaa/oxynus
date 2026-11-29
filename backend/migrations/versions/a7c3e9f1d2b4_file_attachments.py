"""file attachments

Revision ID: a7c3e9f1d2b4
Revises: ce9c93cf6e6c
Create Date: 2026-11-29 06:00:00.000000

Files attached to findings and reports as evidence
(docs/design/file-attachments.md): `file_attachments` links a vault file
to one object, pins the revision that was evidence and keeps the file's
name, size, SHA-256 and type as they were. Rows cascade from their vault;
`file_id` becomes null when the file is deleted for good, so the object
keeps showing what its evidence was.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a7c3e9f1d2b4'
down_revision: Union[str, None] = 'ce9c93cf6e6c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('file_attachments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('file_id', sa.Integer(), nullable=True),
    sa.Column('object_kind', sa.String(length=16), nullable=False),
    sa.Column('object_id', sa.Integer(), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=True),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('size', sa.BigInteger(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('mime', sa.String(length=127), nullable=False),
    sa.Column('note', sa.String(length=200), nullable=True),
    sa.Column('actor', sa.String(length=8), nullable=False),
    sa.Column('agent_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['file_id'], ['vault_files.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('file_attachments', schema=None) as batch_op:
        batch_op.create_index('ix_file_attachment_object', ['vault_id', 'object_kind', 'object_id'], unique=False)
        batch_op.create_index('ix_file_attachment_file', ['file_id', 'object_kind', 'object_id'], unique=True)


def downgrade() -> None:
    with op.batch_alter_table('file_attachments', schema=None) as batch_op:
        batch_op.drop_index('ix_file_attachment_file')
        batch_op.drop_index('ix_file_attachment_object')

    op.drop_table('file_attachments')
