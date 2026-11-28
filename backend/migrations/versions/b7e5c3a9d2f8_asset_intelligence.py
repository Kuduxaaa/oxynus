"""asset intelligence

Revision ID: b7e5c3a9d2f8
Revises: a4d7e2c9f1b6
Create Date: 2026-11-28 21:00:00.000000

Asset Intelligence (docs/guides/assets.md): `research_assets` per vault with
`asset_observations`, `asset_relations`, `asset_events` and one
`asset_sync_states` row per vault, all cascading from the vault (and
from the asset). Types and states are plain strings, so no database
enum types are created; annotations gain the `ASSET` kind (a new
PostgreSQL enum value; SQLite stores the enum as text of the same
length, so its column is unchanged).

The earlier `assets` table (target-scoped, never written by the
application) is retired, not dropped: its rows stay where they are, and
rows of the types the new model knows are copied into `research_assets`
under their target's vault, review `discovered`, origin `import`.
Additive: no existing data changes. The downgrade drops the new tables
and the annotations of assets; PostgreSQL cannot drop an enum value, so
`ASSET` stays unused.
"""
from typing import Sequence, Union

from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e5c3a9d2f8'
down_revision: Union[str, Sequence[str], None] = 'a4d7e2c9f1b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LEGACY_TYPES = {
    'SUBDOMAIN':      'subdomain',
    'IP_ADDRESS':     'ip',
    'SERVICE':        'service',
    'PORT':           'service',
    'URL':            'endpoint',
    'ENDPOINT':       'endpoint',
    'PARAMETER':      'parameter',
    'TECHNOLOGY':     'technology',
    'SSL_CERT':       'certificate',
    'EMAIL':          'email',
    'WEBSOCKET':      'websocket',
    'GRAPHQL_SCHEMA': 'api',
    'S3_BUCKET':      'cloud_resource',
    'CLOUD_RESOURCE': 'cloud_resource',
}


def timestamps() -> list:
    """
    The id and audit columns every table shares.
    """

    return [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    ]


def copy_legacy() -> None:
    """
    Copy the retired table's rows of known types into `research_assets`.
    """

    bind = op.get_bind()

    if not sa.inspect(bind).has_table('assets'):
        return

    rows = bind.execute(sa.text(
        'SELECT a.asset_type, a.value, a.asset_confidence, a.first_seen_at, a.last_seen_at, t.vault_id '
        'FROM assets a JOIN targets t ON t.id = a.target_id WHERE t.vault_id IS NOT NULL ORDER BY a.id'
    )).all()

    seen = set()
    now = datetime.now(timezone.utc)
    table = sa.table(
        'research_assets',
        *[sa.column(name) for name in (
            'vault_id', 'asset_type', 'key', 'value', 'review', 'scope', 'active', 'first_seen_at', 'last_seen_at',
            'observation_count', 'confidence', 'origin', 'actor',
        )],
        *[sa.column(name, sa.JSON()) for name in ('sources', 'attributes', 'custom_fields')],
    )

    for legacy_type, value, confidence, first_seen, last_seen, vault_id in rows:
        kind = LEGACY_TYPES.get(str(legacy_type).upper())
        key = str(value or '').strip().lower()[:512]

        if kind is None or not key or (vault_id, kind, key) in seen:
            continue

        seen.add((vault_id, kind, key))
        score = min(max(float(confidence or 100) / 100.0, 0.0), 1.0)

        op.bulk_insert(table, [{
            'vault_id':          vault_id,
            'asset_type':        kind,
            'key':               key,
            'value':             str(value)[:2048],
            'review':            'discovered',
            'scope':             'unknown',
            'active':            True,
            'first_seen_at':     first_seen or now,
            'last_seen_at':      last_seen or now,
            'observation_count': 1,
            'confidence':        score,
            'sources':           {'import': {'count': 1, 'confidence': score}},
            'attributes':        {'legacy': True},
            'custom_fields':     {},
            'origin':            'import',
            'actor':             'system',
        }])


def upgrade() -> None:
    """Upgrade schema."""
    if op.get_bind().dialect.name == 'postgresql':
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE annotationkind ADD VALUE IF NOT EXISTS 'ASSET'")

    op.create_table('research_assets',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('asset_type', sa.String(length=16), nullable=False),
    sa.Column('key', sa.String(length=512), nullable=False),
    sa.Column('value', sa.Text(), nullable=False),
    sa.Column('host', sa.String(length=255), nullable=True),
    sa.Column('review', sa.String(length=12), server_default='discovered', nullable=False),
    sa.Column('scope', sa.String(length=8), server_default='unknown', nullable=False),
    sa.Column('active', sa.Boolean(), server_default=sa.true(), nullable=False),
    sa.Column('first_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('observation_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('confidence', sa.Float(), server_default='0', nullable=False),
    sa.Column('sources', sa.JSON(), nullable=False),
    sa.Column('attributes', sa.JSON(), nullable=False),
    sa.Column('custom_fields', sa.JSON(), nullable=False),
    sa.Column('origin', sa.String(length=16), nullable=False),
    sa.Column('actor', sa.String(length=8), server_default='system', nullable=False),
    *timestamps(),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('vault_id', 'asset_type', 'key', name='uq_research_asset_key')
    )
    with op.batch_alter_table('research_assets', schema=None) as batch_op:
        batch_op.create_index('ix_research_asset_host', ['vault_id', 'host'], unique=False)
        batch_op.create_index('ix_research_asset_review', ['vault_id', 'review', 'asset_type'], unique=False)
        batch_op.create_index('ix_research_asset_seen', ['vault_id', 'last_seen_at', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_research_assets_id'), ['id'], unique=False)

    op.create_table('asset_observations',
    sa.Column('asset_id', sa.Integer(), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('source_kind', sa.String(length=16), nullable=False),
    sa.Column('source_ref', sa.String(length=64), nullable=False),
    sa.Column('source_id', sa.Integer(), nullable=True),
    sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('confidence', sa.Float(), nullable=False),
    sa.Column('details', sa.JSON(), nullable=False),
    *timestamps(),
    sa.ForeignKeyConstraint(['asset_id'], ['research_assets.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('asset_id', 'source_kind', 'source_ref', name='uq_asset_observation_source')
    )
    with op.batch_alter_table('asset_observations', schema=None) as batch_op:
        batch_op.create_index('ix_asset_observation_time', ['asset_id', 'observed_at', 'id'], unique=False)
        batch_op.create_index('ix_asset_observation_vault', ['vault_id', 'source_kind', 'source_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_asset_observations_id'), ['id'], unique=False)

    op.create_table('asset_relations',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('source_asset_id', sa.Integer(), nullable=False),
    sa.Column('target_asset_id', sa.Integer(), nullable=True),
    sa.Column('relation', sa.String(length=16), nullable=False),
    sa.Column('peer_kind', sa.String(length=8), nullable=False),
    sa.Column('peer_id', sa.Integer(), nullable=False),
    sa.Column('origin', sa.String(length=16), nullable=False),
    sa.Column('sources', sa.JSON(), nullable=False),
    sa.Column('confidence', sa.Float(), nullable=False),
    sa.Column('observation_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('first_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('details', sa.JSON(), nullable=False),
    *timestamps(),
    sa.ForeignKeyConstraint(['source_asset_id'], ['research_assets.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['target_asset_id'], ['research_assets.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source_asset_id', 'relation', 'peer_kind', 'peer_id', name='uq_asset_relation_edge')
    )
    with op.batch_alter_table('asset_relations', schema=None) as batch_op:
        batch_op.create_index('ix_asset_relation_peer', ['vault_id', 'peer_kind', 'peer_id'], unique=False)
        batch_op.create_index('ix_asset_relation_target', ['target_asset_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_asset_relations_id'), ['id'], unique=False)

    op.create_table('asset_events',
    sa.Column('asset_id', sa.Integer(), nullable=False),
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('actor', sa.String(length=8), nullable=False),
    sa.Column('details', sa.JSON(), nullable=False),
    *timestamps(),
    sa.ForeignKeyConstraint(['asset_id'], ['research_assets.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('asset_events', schema=None) as batch_op:
        batch_op.create_index('ix_asset_event_asset', ['asset_id', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_asset_events_id'), ['id'], unique=False)

    op.create_table('asset_sync_states',
    sa.Column('vault_id', sa.Integer(), nullable=False),
    sa.Column('flow_watermark', sa.Integer(), server_default='0', nullable=False),
    sa.Column('synced_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('rebuilt_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('stats', sa.JSON(), nullable=False),
    *timestamps(),
    sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('vault_id')
    )
    with op.batch_alter_table('asset_sync_states', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_asset_sync_states_id'), ['id'], unique=False)

    copy_legacy()


def downgrade() -> None:
    """Downgrade schema."""
    annotated = "SELECT id FROM annotations WHERE object_kind = 'ASSET'"

    op.execute(f'DELETE FROM annotation_tags WHERE annotation_id IN ({annotated})')
    op.execute("DELETE FROM annotations WHERE object_kind = 'ASSET'")

    for table, indexes in (
        ('asset_sync_states', ('ix_asset_sync_states_id',)),
        ('asset_events', ('ix_asset_events_id', 'ix_asset_event_asset')),
        ('asset_relations', ('ix_asset_relations_id', 'ix_asset_relation_target', 'ix_asset_relation_peer')),
        ('asset_observations', ('ix_asset_observations_id', 'ix_asset_observation_vault', 'ix_asset_observation_time')),
        ('research_assets', ('ix_research_assets_id', 'ix_research_asset_seen', 'ix_research_asset_review', 'ix_research_asset_host')),
    ):
        with op.batch_alter_table(table, schema=None) as batch_op:
            for index in indexes:
                batch_op.drop_index(index)

        op.drop_table(table)
