"""
Signature history: list the templates kept before each change (a user's
edit or a built-in update; `app.services.signature_history`) and restore
one into a user signature.
"""

from typing import List

from sqlalchemy import select

from app.core.exceptions import ConflictError, NotFoundError
from app.models import SignatureSource
from app.models.signature_revision import SignatureRevision
from app.schemas.signature import SignatureDetail, SignatureRevisionRead, SignatureUpdate
from app.services.signature_service import SignatureService


class SignatureRevisionService(SignatureService):
    """
    List and restore kept templates.
    """

    async def revisions(self, id: int) -> List[SignatureRevisionRead]:
        signature = await self.get(id)
        rows = (await self.session.execute(
            select(SignatureRevision).where(SignatureRevision.signature_pk == signature.id).order_by(SignatureRevision.id.desc())
        )).scalars().all()

        return [SignatureRevisionRead.model_validate(row) for row in rows]

    async def restore(self, id: int, revision_id: int) -> SignatureDetail:
        """
        Put a kept template back into a user signature; the template it
        replaces is kept first.

        Raises:
            ConflictError: A built-in signature (read-only).
            NotFoundError: The revision is not this signature's.
        """

        signature = await self.get(id)

        if signature.source == SignatureSource.BUILTIN:
            raise ConflictError('Built-in signatures are read-only; duplicate it to make changes')

        revision = await self.session.get(SignatureRevision, revision_id)

        if revision is None or revision.signature_pk != signature.id:
            raise NotFoundError('Signature revision', revision_id)

        return await self.update(id, SignatureUpdate(template=revision.template))
