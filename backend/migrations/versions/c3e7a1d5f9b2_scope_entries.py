"""typed scope entries

Revision ID: c3e7a1d5f9b2
Revises: b8d4f2a6c1e3
Create Date: 2026-11-30 12:00:00

Every vault's `scope_rules` become entries (manual, eligibility unknown,
no dates); invalid legacy patterns become `other` entries, and invalid
exclusions keep excluding. `scope_rules` stays as the scope in effect,
recomputed from the entries, with URL prefixes added under `in_urls` and
`out_urls`. Downgrading drops the entries; `scope_rules` already holds
what was in effect.
"""

import json

from datetime import date
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

from app.core.scope_entries import effective_rules, entries_from_rules


revision: str = 'c3e7a1d5f9b2'
down_revision: Union[str, None] = 'b8d4f2a6c1e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    entries = op.create_table(
        'scope_entries',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vault_id', sa.Integer(), sa.ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False),
        sa.Column('value', sa.String(2048), nullable=False),
        sa.Column('kind', sa.String(16), nullable=False),
        sa.Column('effect', sa.String(8), nullable=False),
        sa.Column('eligibility', sa.String(16), nullable=False, server_default='unknown'),
        sa.Column('source', sa.String(48), nullable=False, server_default='manual'),
        sa.Column('note', sa.String(1000), nullable=True),
        sa.Column('starts_on', sa.Date(), nullable=True),
        sa.Column('ends_on', sa.Date(), nullable=True),
        sa.Column('actor', sa.String(8), nullable=False, server_default='user'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_scope_entries_vault', 'scope_entries', ['vault_id', 'effect'])

    connection = op.get_bind()
    vaults = connection.execute(sa.text('SELECT id, scope_rules FROM vaults')).fetchall()
    rows = []

    for vault_id, stored in vaults:
        rules = json.loads(stored) if isinstance(stored, str) else (stored or {})
        found = entries_from_rules(rules)

        rows += [{'vault_id': vault_id, 'value': entry.value, 'kind': entry.kind, 'effect': entry.effect, 'eligibility': 'unknown', 'source': 'manual', 'actor': 'user'} for entry in found]

        recomputed = effective_rules(found, date.today())
        connection.execute(sa.text('UPDATE vaults SET scope_rules = :rules WHERE id = :id'), {'rules': json.dumps(recomputed), 'id': vault_id})

    if rows:
        op.bulk_insert(entries, rows)


def downgrade() -> None:
    connection = op.get_bind()

    for vault_id, stored in connection.execute(sa.text('SELECT id, scope_rules FROM vaults')).fetchall():
        rules = json.loads(stored) if isinstance(stored, str) else (stored or {})
        connection.execute(sa.text('UPDATE vaults SET scope_rules = :rules WHERE id = :id'), {'rules': json.dumps({'in': rules.get('in') or [], 'out': rules.get('out') or []}), 'id': vault_id})

    op.drop_index('ix_scope_entries_vault', table_name='scope_entries')
    op.drop_table('scope_entries')
