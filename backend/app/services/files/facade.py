"""
The file services of one unit of work.

Routers and MCP tools take this facade, so both interfaces build the same
services the same way.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.runtime.files import FilesRuntime
from app.services.files.attachment_service import FileAttachmentService
from app.services.files.content_service import FileContentService
from app.services.files.redacted_copy import FileRedactedCopies
from app.services.files.file_service import FileService
from app.services.files.lifecycle_service import FileLifecycle
from app.services.files.storage_service import FileStorageService


class FileServices:
    """
    Files, contents, revisions, lifecycle, storage and attachments bound
    to one session.

    Attributes:
        session: Database session of the unit of work.
        bus: Event bus for change announcements.
        runtime: Storage and limits.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, runtime: FilesRuntime):
        self.session = session
        self.bus = bus
        self.runtime = runtime

    @property
    def files(self) -> FileService:
        """
        Create, upload, list, read, rename, move, tag, duplicate and
        archive files.
        """

        return FileService(self.session, self.bus, self.runtime)

    @property
    def content(self) -> FileContentService:
        """
        Text, previews, downloads, integrity, saves, replacements and
        revisions.
        """

        return FileContentService(self.session, self.bus, self.runtime)

    @property
    def redaction(self) -> FileRedactedCopies:
        """
        Redacted copies of text files.
        """

        return FileRedactedCopies(self.session, self.bus, self.runtime)

    @property
    def lifecycle(self) -> FileLifecycle:
        """
        Trash, restore and purge.
        """

        return FileLifecycle(self.session, self.bus, self.runtime)

    @property
    def storage(self) -> FileStorageService:
        """
        Statistics and folders.
        """

        return FileStorageService(self.session, self.bus, self.runtime)

    @property
    def attachments(self) -> FileAttachmentService:
        """
        Files attached to findings and reports.
        """

        return FileAttachmentService(self.session, self.bus, self.runtime)
