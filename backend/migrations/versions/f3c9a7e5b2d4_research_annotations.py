"""research annotations

Revision ID: f3c9a7e5b2d4
Revises: d8a4f6c2e1b3
Create Date: 2026-11-27 12:17:17.628714

Research annotations (docs/guides/annotations.md): vault tags, one annotation per
research object (bookmark, note, tags through annotation_tags) and saved
views. Every table cascades from its vault, and annotation_tags from both
sides. The downgrade drops the enum types again (PostgreSQL).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f3c9a7e5b2d4'
down_revision: Union[str, Sequence[str], None] = 'd8a4f6c2e1b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ENUM_TYPES = ('annotationkind', 'annotationactor', 'viewmodule', 'tagcolor')


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('annotations',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('object_kind', sa.Enum('FLOW', 'TARGET', 'FINDING', name='annotationkind'), nullable=False),
    sa.Column('object_id', sa.Integer(), nullable=False),
    sa.Column('bookmarked', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('actor', sa.Enum('USER', 'AGENT', name='annotationactor'), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('object_kind', 'object_id', name='uq_annotation_object')
    )
    with op.batch_alter_table('annotations', schema=None) as batch_op:
        batch_op.create_index('ix_annotation_vault_kind', ['vault_id', 'object_kind', 'object_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_annotations_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_annotations_vault_id'), ['vault_id'], unique=False)

    op.create_table('saved_views',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('module', sa.Enum('HISTORY', name='viewmodule'), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=False),
    sa.Column('query', sa.JSON(), nullable=False),
    sa.Column('columns', sa.JSON(), nullable=True),
    sa.Column('pinned', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('saved_views', schema=None) as batch_op:
        batch_op.create_index('ix_saved_view_vault_module', ['vault_id', 'module'], unique=False)
        batch_op.create_index(batch_op.f('ix_saved_views_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_saved_views_vault_id'), ['vault_id'], unique=False)

    op.create_table('tags',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=48), nullable=False),
    sa.Column('color', sa.Enum('GRAY', 'RED', 'ORANGE', 'AMBER', 'GREEN', 'TEAL', 'BLUE', 'VIOLET', 'PINK', name='tagcolor'), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('tags', schema=None) as batch_op:
        batch_op.create_index('ix_tag_vault_name', ['vault_id', 'name'], unique=False)
        batch_op.create_index(batch_op.f('ix_tags_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tags_vault_id'), ['vault_id'], unique=False)

    op.create_table('annotation_tags',
    sa.Column('annotation_id', sa.Integer(), nullable=False),
    sa.Column('tag_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['annotation_id'], ['annotations.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('annotation_id', 'tag_id')
    )
    with op.batch_alter_table('annotation_tags', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_annotation_tags_tag_id'), ['tag_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('annotation_tags', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_annotation_tags_tag_id'))

    op.drop_table('annotation_tags')
    with op.batch_alter_table('tags', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_tags_vault_id'))
        batch_op.drop_index(batch_op.f('ix_tags_id'))
        batch_op.drop_index('ix_tag_vault_name')

    op.drop_table('tags')
    with op.batch_alter_table('saved_views', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_saved_views_vault_id'))
        batch_op.drop_index(batch_op.f('ix_saved_views_id'))
        batch_op.drop_index('ix_saved_view_vault_module')

    op.drop_table('saved_views')
    with op.batch_alter_table('annotations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_annotations_vault_id'))
        batch_op.drop_index(batch_op.f('ix_annotations_id'))
        batch_op.drop_index('ix_annotation_vault_kind')

    op.drop_table('annotations')

    for name in ENUM_TYPES:
        sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)

    # PostgreSQL keeps enum types after their tables are dropped; remove
    # them so upgrading again can create them (SQLite has no such types).
    if op.get_bind().dialect.name == 'postgresql':
        for type_name in ('annotationactor', 'annotationkind', 'tagcolor', 'viewmodule'):
            op.execute(sa.text(f'DROP TYPE IF EXISTS {type_name}'))
