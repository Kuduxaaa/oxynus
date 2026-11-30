"""program research: views, notes, policy history, scope facts

Revision ID: c8f3a6d2e9b5
Revises: b7e2d4f8a1c6
Create Date: 2026-12-04 09:00:00

Additive. Programs gain the asset types of their latest scope, when
their scope last changed, and private notes; policy versions and saved
directory views get tables of their own. Existing programs are filled
from their latest scope snapshot, and their current policy becomes the
first policy version.
"""

import hashlib

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'c8f3a6d2e9b5'
down_revision: Union[str, None] = 'b7e2d4f8a1c6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def asset_types(items) -> str:
    kinds = sorted({str(item.get('asset_type') or '').upper() for item in items or [] if item.get('asset_type')})

    return f",{','.join(kinds)}," if kinds else ''


def upgrade() -> None:
    """
    Idempotent: SQLite applies DDL outside the migration's transaction, so
    a run that failed halfway may have left columns and tables behind.
    """

    inspector = sa.inspect(op.get_bind())
    columns = {column['name'] for column in inspector.get_columns('bounty_programs')}
    tables = set(inspector.get_table_names())
    missing = [column for column in (
        sa.Column('asset_types', sa.String(length=300), nullable=True),
        sa.Column('scope_changed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
    ) if column.name not in columns]

    if missing:
        with op.batch_alter_table('bounty_programs') as batch:
            for column in missing:
                batch.add_column(column)

    if 'bounty_policy_snapshots' not in tables:
        op.create_table(
            'bounty_policy_snapshots',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('program_id', sa.Integer(), sa.ForeignKey('bounty_programs.id', ondelete='CASCADE'), nullable=False),
            sa.Column('text', sa.Text(), nullable=False),
            sa.Column('checksum', sa.String(length=64), nullable=False),
            sa.Column('fetched_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index('ix_bounty_policy_program', 'bounty_policy_snapshots', ['program_id', 'id'])

    if 'bounty_program_views' not in tables:
        op.create_table(
            'bounty_program_views',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('name', sa.String(length=64), nullable=False, unique=True),
            sa.Column('query', sa.JSON(), nullable=False),
            sa.Column('pinned', sa.Boolean(), server_default=sa.false(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )

    bind = op.get_bind()
    programs = sa.table('bounty_programs', sa.column('id', sa.Integer), sa.column('policy', sa.Text), sa.column('scope_fetched_at', sa.DateTime), sa.column('asset_types', sa.String), sa.column('scope_changed_at', sa.DateTime))
    snapshots = sa.table('bounty_scope_snapshots', sa.column('id', sa.Integer), sa.column('program_id', sa.Integer), sa.column('items', sa.JSON), sa.column('diff', sa.JSON), sa.column('fetched_at', sa.DateTime))
    policies = sa.table('bounty_policy_snapshots', sa.column('program_id', sa.Integer), sa.column('text', sa.Text), sa.column('checksum', sa.String), sa.column('fetched_at', sa.DateTime))

    for program_id, policy, fetched in bind.execute(sa.select(programs.c.id, programs.c.policy, programs.c.scope_fetched_at)).all():
        latest = bind.execute(sa.select(snapshots.c['items']).where(snapshots.c.program_id == program_id).order_by(snapshots.c.id.desc()).limit(1)).first()
        changed = bind.execute(sa.select(snapshots.c.fetched_at).where(snapshots.c.program_id == program_id, snapshots.c.diff.is_not(None)).order_by(snapshots.c.id.desc()).limit(1)).first()
        values = {}

        if latest is not None:
            values['asset_types'] = asset_types(latest[0]) or None

        if changed is not None and changed[0] is not None:
            values['scope_changed_at'] = changed[0]

        if values:
            bind.execute(programs.update().where(programs.c.id == program_id).values(**values))

        known = bind.execute(sa.select(sa.func.count()).select_from(policies).where(policies.c.program_id == program_id)).scalar_one()

        if policy and not known:
            row = {'program_id': program_id, 'text': policy, 'checksum': hashlib.sha256(policy.encode('utf-8')).hexdigest()}

            if fetched is not None:
                row['fetched_at'] = fetched

            bind.execute(policies.insert().values(**row))


def downgrade() -> None:
    op.drop_table('bounty_program_views')
    op.drop_index('ix_bounty_policy_program', table_name='bounty_policy_snapshots')
    op.drop_table('bounty_policy_snapshots')

    with op.batch_alter_table('bounty_programs') as batch:
        batch.drop_column('notes')
        batch.drop_column('scope_changed_at')
        batch.drop_column('asset_types')
