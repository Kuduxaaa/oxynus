"""flow bodies apart from flows

Revision ID: b7e2d4f8a1c6
Revises: a5d9c3f7e1b4
Create Date: 2026-12-03 14:00:00

Moves captured request and response bodies out of `proxy_flows` into
`flow_blobs`, one row per distinct content keyed by its SHA-256; flows
keep the hash. Existing bodies are copied in batches before the old
columns are dropped; the downgrade copies them back.
"""

import hashlib

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op


revision: str = 'b7e2d4f8a1c6'
down_revision: Union[str, None] = 'a5d9c3f7e1b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


BATCH = 200


def blobs_table() -> sa.Table:
    return sa.table('flow_blobs', sa.column('sha256', sa.String), sa.column('size', sa.Integer), sa.column('data', sa.LargeBinary))


def upgrade() -> None:
    op.create_table(
        'flow_blobs',
        sa.Column('sha256', sa.String(length=64), primary_key=True),
        sa.Column('size', sa.Integer(), nullable=False),
        sa.Column('data', sa.LargeBinary(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    with op.batch_alter_table('proxy_flows') as batch:
        batch.add_column(sa.Column('request_sha', sa.String(length=64), nullable=True))
        batch.add_column(sa.Column('response_sha', sa.String(length=64), nullable=True))

    bind = op.get_bind()
    flows = sa.table('proxy_flows', sa.column('id', sa.Integer), sa.column('request_body', sa.LargeBinary), sa.column('response_body', sa.LargeBinary), sa.column('request_sha', sa.String), sa.column('response_sha', sa.String))
    blobs = blobs_table()
    stored = set()
    after = 0

    while True:
        rows = bind.execute(sa.select(flows.c.id, flows.c.request_body, flows.c.response_body).where(flows.c.id > after).order_by(flows.c.id).limit(BATCH)).all()

        if not rows:
            break

        new_blobs = []

        for flow_id, request, response in rows:
            shas = {}

            for side, data in (('request_sha', request), ('response_sha', response)):
                if data:
                    data = bytes(data)
                    sha = hashlib.sha256(data).hexdigest()
                    shas[side] = sha

                    if sha not in stored:
                        stored.add(sha)
                        new_blobs.append({'sha256': sha, 'size': len(data), 'data': data})

            if shas:
                bind.execute(flows.update().where(flows.c.id == flow_id).values(**shas))

        if new_blobs:
            bind.execute(blobs.insert(), new_blobs)

        after = rows[-1][0]

    with op.batch_alter_table('proxy_flows') as batch:
        batch.drop_column('request_body')
        batch.drop_column('response_body')
        batch.create_index('ix_proxy_flows_request_sha', ['request_sha'])
        batch.create_index('ix_proxy_flows_response_sha', ['response_sha'])


def downgrade() -> None:
    with op.batch_alter_table('proxy_flows') as batch:
        batch.add_column(sa.Column('request_body', sa.LargeBinary(), nullable=True))
        batch.add_column(sa.Column('response_body', sa.LargeBinary(), nullable=True))

    bind = op.get_bind()
    flows = sa.table('proxy_flows', sa.column('id', sa.Integer), sa.column('request_body', sa.LargeBinary), sa.column('response_body', sa.LargeBinary), sa.column('request_sha', sa.String), sa.column('response_sha', sa.String))
    blobs = blobs_table()

    for side in ('request', 'response'):
        sha = flows.c[f'{side}_sha']
        body = sa.select(blobs.c.data).where(blobs.c.sha256 == sha).scalar_subquery()
        bind.execute(flows.update().where(sha.is_not(None)).values(**{f'{side}_body': body}))

    with op.batch_alter_table('proxy_flows') as batch:
        batch.drop_index('ix_proxy_flows_request_sha')
        batch.drop_index('ix_proxy_flows_response_sha')
        batch.drop_column('request_sha')
        batch.drop_column('response_sha')

    op.drop_table('flow_blobs')
