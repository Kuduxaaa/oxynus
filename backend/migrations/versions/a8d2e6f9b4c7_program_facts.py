"""program facts

Revision ID: a8d2e6f9b4c7
Revises: f7c1d5e8a3b6
Create Date: 2026-12-01 20:00:00

Additive: the program facts the directory filters and sorts by (when it
started, triage, fast payments, safe harbor, open scope, splitting, the
researcher's reports and earnings) and the latest scope size, as columns
instead of read from stored JSON. Filled from the stored provider fields
and the latest snapshots. Columns or the index already present (from an
interrupted run on SQLite, whose DDL is not transactional) are kept.
"""

from datetime import datetime
from typing import Any, Optional, Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'a8d2e6f9b4c7'
down_revision: Union[str, None] = 'f7c1d5e8a3b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


COLUMNS = (
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('triage_active', sa.Boolean(), nullable=True),
    sa.Column('fast_payments', sa.Boolean(), nullable=True),
    sa.Column('safe_harbor', sa.Boolean(), nullable=True),
    sa.Column('open_scope', sa.Boolean(), nullable=True),
    sa.Column('bounty_splitting', sa.Boolean(), nullable=True),
    sa.Column('my_reports', sa.Integer(), nullable=True),
    sa.Column('my_valid_reports', sa.Integer(), nullable=True),
    sa.Column('my_earned', sa.Float(), nullable=True),
    sa.Column('scope_count', sa.Integer(), nullable=False, server_default='0'),
)


def flag(raw: dict, key: str) -> Optional[bool]:
    value = raw.get(key)

    return value if isinstance(value, bool) else None


def number(raw: dict, key: str, kind: Any) -> Optional[Any]:
    value = raw.get(key)

    return kind(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def moment(value: Any) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00')) if value else None
    except ValueError:
        return None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    present = {column['name'] for column in inspector.get_columns('bounty_programs')}
    missing = [column for column in COLUMNS if column.name not in present]

    if missing:
        with op.batch_alter_table('bounty_programs') as batch:
            for column in missing:
                batch.add_column(column.copy())

    if 'ix_bounty_program_name' not in {index['name'] for index in inspector.get_indexes('bounty_programs')}:
        op.create_index('ix_bounty_program_name', 'bounty_programs', ['name'])

    programs = sa.table('bounty_programs', sa.column('id', sa.Integer()), sa.column('raw', sa.JSON()), *[sa.column(column.name, column.type) for column in COLUMNS])
    snapshots = sa.table('bounty_scope_snapshots', sa.column('id', sa.Integer()), sa.column('program_id', sa.Integer()), sa.column('items', sa.JSON()))

    latest = {}

    for row in bind.execute(sa.select(snapshots.c.id, snapshots.c.program_id, snapshots.c['items']).order_by(snapshots.c.id)):
        latest[row.program_id] = len(row._mapping['items'] or [])

    for row in bind.execute(sa.select(programs.c.id, programs.c.raw)).fetchall():
        raw = row.raw or {}
        bind.execute(programs.update().where(programs.c.id == row.id).values(
            started_at       = moment(raw.get('started_accepting_at')),
            triage_active    = flag(raw, 'triage_active'),
            fast_payments    = flag(raw, 'fast_payments'),
            safe_harbor      = flag(raw, 'gold_standard_safe_harbor'),
            open_scope       = flag(raw, 'open_scope'),
            bounty_splitting = flag(raw, 'allows_bounty_splitting'),
            my_reports       = number(raw, 'number_of_reports_for_user', int),
            my_valid_reports = number(raw, 'number_of_valid_reports_for_user', int),
            my_earned        = number(raw, 'bounty_earned_for_user', float),
            scope_count      = latest.get(row.id, 0),
        ))


def downgrade() -> None:
    op.drop_index('ix_bounty_program_name', table_name='bounty_programs')

    with op.batch_alter_table('bounty_programs') as batch:
        for column in reversed(COLUMNS):
            batch.drop_column(column.name)
