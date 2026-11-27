"""
Lookups, checks and events shared by the note services.

Everything is vault-scoped: a note, folder or tag of another vault is
reported exactly like one that does not exist.
"""

from typing import Iterable, List, Sequence, Tuple

from app.core.exceptions import InvalidValueError, NotFoundError
from app.core.redaction import in_agent_call
from app.models import Note, NoteFolder, Tag
from app.repositories import (
    NoteFolderRepository,
    NoteLinkRepository,
    NoteObjectRepository,
    NoteRepository,
    NoteRevisionRepository,
    TagRepository,
)
from app.schemas.notes import NoteSummary
from app.services.base import BaseService
from app.services.notes.views import note_summary
from app.services.vault_service import VaultService


EVENT = 'note.updated'

DELETED_EVENT = 'note.deleted'

FOLDER_EVENT = 'note.folder.updated'


def current_actor() -> str:
    """
    Who is writing: `agent` inside an MCP call, else `user`.
    """

    return 'agent' if in_agent_call() else 'user'


class NoteAccess(BaseService):
    """
    Repositories, ownership checks and events of the note services.
    """

    @property
    def notes(self) -> NoteRepository:
        """
        Note repository bound to this unit of work.
        """

        return NoteRepository(self.session)

    @property
    def folders(self) -> NoteFolderRepository:
        """
        Folder repository.
        """

        return NoteFolderRepository(self.session)

    @property
    def revisions(self) -> NoteRevisionRepository:
        """
        Revision repository.
        """

        return NoteRevisionRepository(self.session)

    @property
    def links(self) -> NoteLinkRepository:
        """
        Reference repository.
        """

        return NoteLinkRepository(self.session)

    @property
    def objects(self) -> NoteObjectRepository:
        """
        Labels of referenced objects.
        """

        return NoteObjectRepository(self.session)

    async def vault(self, vault_id: int) -> None:
        """
        Require the vault of the route or tool call.

        Raises:
            NotFoundError: The vault does not exist.
        """

        await VaultService(self.session, self.bus).get(vault_id)

    async def owned(self, vault_id: int, note_id: int) -> Note:
        """
        A note of a vault.

        Raises:
            NotFoundError: It does not exist or belongs to another vault.
        """

        note = await self.notes.get(note_id)

        if note is None or note.vault_id != vault_id:
            raise NotFoundError('Note', note_id)

        return note

    async def folder(self, vault_id: int, folder_id: int) -> NoteFolder:
        """
        A folder of a vault.

        Raises:
            NotFoundError: It does not exist or belongs to another vault.
        """

        folder = await self.folders.get(folder_id)

        if folder is None or folder.vault_id != vault_id:
            raise NotFoundError('Note folder', folder_id)

        return folder

    async def vault_tags(self, vault_id: int, tag_ids: Iterable[int]) -> List[Tag]:
        """
        Resolve tag ids that must all belong to the vault, in order.

        Raises:
            InvalidValueError: A tag does not exist in this vault.
        """

        requested = list(dict.fromkeys(tag_ids))
        found = {tag.id: tag for tag in await TagRepository(self.session).of_vault(vault_id, requested)}
        missing = [tag_id for tag_id in requested if tag_id not in found]

        if missing:
            raise InvalidValueError('Unknown tags for this vault', details={'field': 'tag_ids', 'tag_ids': missing})

        return [found[tag_id] for tag_id in requested]

    async def summaries(self, rows: Sequence[Tuple[Note, str]]) -> List[NoteSummary]:
        """
        Summaries of notes with their reference counts, in one extra query.

        Args:
            rows: (note, start of its body) pairs.

        Returns:
            Summaries in the same order.
        """

        counts = await self.links.counts([note.id for note, _ in rows])

        return [note_summary(note, head, counts.get(note.id, 0)) for note, head in rows]

    async def changed(self, action: str, note: Note) -> None:
        """
        Announce a change to a note: its summary without any body text.
        """

        summary = (await self.summaries([(note, '')]))[0].model_dump(mode='json', exclude={'excerpt'})

        await self.announce(EVENT, {'action': action, 'note': summary}, vault_id=note.vault_id)
