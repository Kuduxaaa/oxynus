"""
Stored bodies of captured flows (`models/flow_blob.py`).

Bodies are written once per content: an insert that meets a hash already
stored does nothing, so concurrent writers never conflict. A flow's body
set through the ORM (`ProxyFlow.request_body = …`) is stored by the
`before_flush` hook in `models/blob_store.py`; rows inserted in bulk go
through `stage_bodies`. Bodies no flow refers to are removed by `prune_orphans`,
and `verify` recomputes every hash.
"""

from typing import Any, Dict, List, Tuple

from sqlalchemy import delete, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.blob_store import BATCH, SIDES, blob_rows, digest, insert_ignoring
from app.models.flow_blob import FlowBlob
from app.models.proxy_flow import ProxyFlow


async def stage_bodies(session: AsyncSession, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Flow rows for a bulk insert: their bodies stored, and replaced by
    their hashes (`request_sha`, `response_sha`).
    """

    staged = []
    bodies = []

    for row in rows:
        row = dict(row)

        for side in SIDES:
            data = row.pop(f'{side}_body', None)
            row[f'{side}_sha'] = digest(data) if data else None

            if data:
                bodies.append(data)

        staged.append(row)

    blobs = blob_rows(bodies)

    if blobs:
        dialect = session.get_bind().dialect.name

        for start in range(0, len(blobs), BATCH):
            await session.execute(insert_ignoring(dialect, blobs[start:start + BATCH]))

    return staged


def referenced():
    """
    Condition: some flow refers to the blob.
    """

    return exists().where(or_(ProxyFlow.request_sha == FlowBlob.sha256, ProxyFlow.response_sha == FlowBlob.sha256))


async def prune_orphans(session: AsyncSession) -> int:
    """
    Delete the bodies no flow refers to any more; returns how many.
    """

    result = await session.execute(delete(FlowBlob).where(~referenced()).execution_options(synchronize_session=False))

    return int(result.rowcount or 0)


async def verify(session: AsyncSession) -> Tuple[int, List[str]]:
    """
    Recompute every stored body's hash: (bodies checked, hashes that no
    longer match their content).
    """

    checked = 0
    broken: List[str] = []
    after = ''

    while True:
        rows = (await session.execute(select(FlowBlob.sha256, FlowBlob.data).where(FlowBlob.sha256 > after).order_by(FlowBlob.sha256).limit(BATCH))).all()

        if not rows:
            return checked, broken

        for sha, data in rows:
            checked += 1

            if digest(data) != sha:
                broken.append(sha)

        after = rows[-1][0]


async def stats(session: AsyncSession) -> Tuple[int, int, int, int]:
    """
    (bodies, bytes, flow sides referring to a body, orphaned bodies).
    """

    bodies, size = (await session.execute(select(func.count(FlowBlob.sha256), func.coalesce(func.sum(FlowBlob.size), 0)))).one()
    sides = (await session.execute(select(func.count(ProxyFlow.request_sha) + func.count(ProxyFlow.response_sha)))).scalar_one()
    orphans = (await session.execute(select(func.count(FlowBlob.sha256)).where(~referenced()))).scalar_one()

    return int(bodies), int(size), int(sides or 0), int(orphans)
