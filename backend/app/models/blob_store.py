"""
Writing captured bodies once per content (`models/flow_blob.py`).

`before_flush` stores the bodies set on new or changed flows
(`ProxyFlow.request_body = …`) before their rows are written; an insert
that meets a hash already stored does nothing, so concurrent writers
never conflict. Bulk inserts use `repositories/flow_blobs.stage_bodies`.
"""

import hashlib

from typing import Any, Dict, Iterable, List

from sqlalchemy import event
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.flow_blob import FlowBlob
from app.models.proxy_flow import ProxyFlow


SIDES = ('request', 'response')

BATCH = 200


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def insert_ignoring(dialect: str, rows: List[Dict[str, Any]]):
    """
    INSERT of blob rows that skips hashes already stored.
    """

    insert = pg_insert if dialect == 'postgresql' else sqlite_insert

    return insert(FlowBlob).values(rows).on_conflict_do_nothing(index_elements=['sha256'])


def blob_rows(bodies: Iterable[bytes]) -> List[Dict[str, Any]]:
    """
    One row per distinct body.
    """

    seen: Dict[str, Dict[str, Any]] = {}

    for data in bodies:
        if data:
            sha = digest(data)
            seen.setdefault(sha, {'sha256': sha, 'size': len(data), 'data': data})

    return list(seen.values())


@event.listens_for(Session, 'before_flush')
def store_pending_bodies(session: Session, _context: Any, _instances: Any) -> None:
    """
    Store the bodies set on new or changed flows before their rows are
    written.
    """

    bodies = []

    for flow in list(session.new) + list(session.dirty):
        if not isinstance(flow, ProxyFlow):
            continue

        for side in SIDES:
            pending = flow.__dict__.get(f'_pending_{side}')

            if pending and flow.__dict__.get(f'_stored_{side}') is not pending:
                bodies.append(pending)
                flow.__dict__[f'_stored_{side}'] = pending

    rows = blob_rows(bodies)

    if not rows:
        return

    dialect = session.get_bind().dialect.name

    for start in range(0, len(rows), BATCH):
        session.execute(insert_ignoring(dialect, rows[start:start + BATCH]))
