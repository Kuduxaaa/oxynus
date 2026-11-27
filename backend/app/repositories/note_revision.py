"""
Note revision queries.
"""

from typing import List, Optional, Sequence, Tuple

from sqlalchemy import delete, func, select
from sqlalchemy.orm import defer

from app.models import NoteRevision
from app.repositories.base import BaseRepository


class NoteRevisionRepository(BaseRepository[NoteRevision]):
    """
    Data access for note revisions.
    """

    model = NoteRevision

    async def latest(self, note_id: int) -> Optional[NoteRevision]:
        """
        A note's newest revision.
        """

        found = await self.all(
            select(NoteRevision).where(NoteRevision.note_id == note_id).order_by(NoteRevision.id.desc()).limit(1)
        )

        return found[0] if found else None

    async def history(self, note_id: int) -> List[NoteRevision]:
        """
        A note's revisions without their bodies, newest first.
        """

        return await self.all(
            select(NoteRevision)
            .options(defer(NoteRevision.body))
            .where(NoteRevision.note_id == note_id)
            .order_by(NoteRevision.id.desc())
        )

    async def sizes(self, note_id: int) -> List[Tuple[int, int]]:
        """
        Id and body size of every revision of a note, newest first.
        """

        result = await self.session.execute(
            select(NoteRevision.id, NoteRevision.size).where(NoteRevision.note_id == note_id).order_by(NoteRevision.id.desc())
        )

        return [(int(revision_id), int(size)) for revision_id, size in result.all()]

    async def count_for(self, note_id: int) -> int:
        """
        Revisions kept for a note.
        """

        result = await self.session.execute(select(func.count()).where(NoteRevision.note_id == note_id))

        return int(result.scalar_one())

    async def delete_ids(self, ids: Sequence[int]) -> None:
        """
        Delete revisions by id.
        """

        if ids:
            await self.session.execute(
                delete(NoteRevision).where(NoteRevision.id.in_(list(ids))).execution_options(synchronize_session=False)
            )
