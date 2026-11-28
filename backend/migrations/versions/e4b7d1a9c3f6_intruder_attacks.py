"""intruder attacks

Revision ID: e4b7d1a9c3f6
Revises: c6d2a8f4e1b9
Create Date: 2026-11-28 09:00:00.000000

Intruder (docs/guides/intruder.md): `attacks` per vault and `attack_results`
per attack, both cascading from their owner. Status, strategy and actor
are plain strings, so no database enum types are created. Attack results
saved to history are flows with `source = INTRUDER`: PostgreSQL gets the
new enum value; SQLite stores the enum as text and only needs the column
type redeclared. Additive: no existing data changes. The downgrade
deletes flows saved from attacks and their annotations, because the old
schema cannot represent them; PostgreSQL cannot drop an enum value, so
the value stays unused.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e4b7d1a9c3f6'
down_revision: Union[str, Sequence[str], None] = 'c6d2a8f4e1b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_SOURCE = sa.Enum('PROXY', 'REPLAY', 'IMPORT', name='flowsource')

NEW_SOURCE = sa.Enum('PROXY', 'REPLAY', 'IMPORT', 'INTRUDER', name='flowsource')


def upgrade() -> None:
    """Upgrade schema."""
    if op.get_bind().dialect.name == 'postgresql':
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE flowsource ADD VALUE IF NOT EXISTS 'INTRUDER'")

    else:
        with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
            batch_op.alter_column('source', existing_type=OLD_SOURCE, type_=NEW_SOURCE, existing_nullable=False)

    op.create_table('attacks',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('status', sa.String(length=16), server_default='draft', nullable=False),
    sa.Column('actor', sa.String(length=8), server_default='user', nullable=False),
    sa.Column('strategy', sa.String(length=16), nullable=False),
    sa.Column('source_flow_id', sa.Integer(), nullable=True),
    sa.Column('scheme', sa.String(length=8), nullable=False),
    sa.Column('host', sa.String(length=255), nullable=False),
    sa.Column('port', sa.Integer(), nullable=False),
    sa.Column('template', sa.Text(), nullable=False),
    sa.Column('positions', sa.JSON(), nullable=False),
    sa.Column('payload_sets', sa.JSON(), nullable=False),
    sa.Column('matchers', sa.JSON(), nullable=False),
    sa.Column('options', sa.JSON(), nullable=False),
    sa.Column('total', sa.Integer(), server_default='0', nullable=False),
    sa.Column('sent', sa.Integer(), server_default='0', nullable=False),
    sa.Column('errors', sa.Integer(), server_default='0', nullable=False),
    sa.Column('matched', sa.Integer(), server_default='0', nullable=False),
    sa.Column('next_index', sa.Integer(), server_default='0', nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('attacks', schema=None) as batch_op:
        batch_op.create_index('ix_attack_status', ['status'], unique=False)
        batch_op.create_index('ix_attack_vault_id_desc', ['vault_id', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attacks_id'), ['id'], unique=False)

    op.create_table('attack_results',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('attack_id', sa.Integer(), nullable=False),
    sa.Column('idx', sa.Integer(), nullable=False),
    sa.Column('payloads', sa.JSON(), nullable=False),
    sa.Column('payload_text', sa.Text(), nullable=True),
    sa.Column('method', sa.String(length=16), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('request_headers', sa.JSON(), nullable=False),
    sa.Column('request_body', sa.LargeBinary(), nullable=True),
    sa.Column('request_size', sa.Integer(), server_default='0', nullable=False),
    sa.Column('request_truncated', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('status_code', sa.Integer(), server_default='0', nullable=False),
    sa.Column('response_headers', sa.JSON(), nullable=False),
    sa.Column('response_body', sa.LargeBinary(), nullable=True),
    sa.Column('response_size', sa.Integer(), server_default='0', nullable=False),
    sa.Column('response_truncated', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('mime_type', sa.String(length=255), nullable=True),
    sa.Column('duration_ms', sa.Integer(), server_default='0', nullable=False),
    sa.Column('matched', sa.JSON(), nullable=False),
    sa.Column('is_match', sa.Boolean(), server_default=sa.false(), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('sent', sa.Boolean(), server_default=sa.true(), nullable=False),
    sa.Column('attempts', sa.SmallInteger(), server_default='1', nullable=False),
    sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['attack_id'], ['attacks.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('attack_id', 'idx', name='uq_attack_result_idx')
    )
    with op.batch_alter_table('attack_results', schema=None) as batch_op:
        batch_op.create_index('ix_attack_result_length', ['attack_id', 'response_size', 'idx'], unique=False)
        batch_op.create_index('ix_attack_result_status', ['attack_id', 'status_code', 'idx'], unique=False)
        batch_op.create_index('ix_attack_result_time', ['attack_id', 'duration_ms', 'idx'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('attack_results', schema=None) as batch_op:
        batch_op.drop_index('ix_attack_result_time')
        batch_op.drop_index('ix_attack_result_status')
        batch_op.drop_index('ix_attack_result_length')

    op.drop_table('attack_results')
    with op.batch_alter_table('attacks', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_attacks_id'))
        batch_op.drop_index('ix_attack_vault_id_desc')
        batch_op.drop_index('ix_attack_status')

    op.drop_table('attacks')

    saved = (
        "SELECT id FROM annotations WHERE object_kind = 'FLOW' AND object_id IN "
        "(SELECT id FROM proxy_flows WHERE source = 'INTRUDER')"
    )

    op.execute(f'DELETE FROM annotation_tags WHERE annotation_id IN ({saved})')
    op.execute(f'DELETE FROM annotations WHERE id IN ({saved})')
    op.execute("DELETE FROM proxy_flows WHERE source = 'INTRUDER'")

    if op.get_bind().dialect.name != 'postgresql':
        with op.batch_alter_table('proxy_flows', schema=None) as batch_op:
            batch_op.alter_column('source', existing_type=NEW_SOURCE, type_=OLD_SOURCE, existing_nullable=False)
