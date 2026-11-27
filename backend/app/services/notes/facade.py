"""
The note services of one unit of work.

Routers and MCP tools take this facade, so both interfaces build the same
services the same way.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.services.notes.export_service import NoteExportService
from app.services.notes.folder_service import NoteFolderService
from app.services.notes.link_service import NoteLinkService
from app.services.notes.note_service import NoteService
from app.services.notes.revision_service import NoteRevisionService


class NoteServices:
    """
    Notes, folders, revisions, references and exports bound to one
    session.

    Attributes:
        session: Database session of the unit of work.
        bus: Event bus for change announcements.
    """

    def __init__(self, session: AsyncSession, bus: EventBus):
        self.session = session
        self.bus = bus

    @property
    def notes(self) -> NoteService:
        """
        List, search, read, create, change, archive and delete notes.
        """

        return NoteService(self.session, self.bus)

    @property
    def folders(self) -> NoteFolderService:
        """
        The folder tree.
        """

        return NoteFolderService(self.session, self.bus)

    @property
    def revisions(self) -> NoteRevisionService:
        """
        Revision history and restore.
        """

        return NoteRevisionService(self.session, self.bus)

    @property
    def links(self) -> NoteLinkService:
        """
        Backlinks and the reference graph.
        """

        return NoteLinkService(self.session, self.bus)

    @property
    def exports(self) -> NoteExportService:
        """
        Markdown exports.
        """

        return NoteExportService(self.session, self.bus)
