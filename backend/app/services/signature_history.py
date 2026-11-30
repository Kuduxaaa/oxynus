"""
Keeping a signature's template before it changes (`app.services.
signature_revisions` lists and restores them). Separate from the
signature service so both it and the history service can use it.
"""

import hashlib

from sqlalchemy import delete, select

from app.core.agents.context import in_agent_call
from app.models import Signature, SignatureSource
from app.models.signature_revision import SignatureRevision


KEEP = 50


def checksum(template: str) -> str:
    return hashlib.sha256((template or '').encode('utf-8')).hexdigest()


async def keep(session, signature: Signature, new_template: str) -> None:
    """
    Keep the signature's current template before it becomes
    `new_template`; nothing when it does not change.
    """

    if (signature.template or '') == new_template:
        return

    source = 'builtin' if signature.source == SignatureSource.BUILTIN else 'user'
    session.add(SignatureRevision(
        signature_pk = signature.id,
        version      = signature.version,
        template     = signature.template or '',
        checksum     = checksum(signature.template or ''),
        source       = source,
        actor        = 'agent' if in_agent_call() else 'user',
    ))
    await session.flush()

    stale = (await session.execute(
        select(SignatureRevision.id).where(SignatureRevision.signature_pk == signature.id).order_by(SignatureRevision.id.desc()).offset(KEEP)
    )).scalars().all()

    if stale:
        await session.execute(delete(SignatureRevision).where(SignatureRevision.id.in_(stale)))
