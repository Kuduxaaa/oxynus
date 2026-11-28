"""
Research notebook use cases (`docs/guides/notes.md`), shared by REST and MCP.

| Module | Concern |
|---|---|
| `access` | Repositories, ownership checks, actor and events |
| `content` | Saving title and body: bounds, facts, references, revisions |
| `note_service` | List and search, read, create, change, append, archive, delete |
| `revision_service` | Revision list, read and restore |
| `folder_service` | The folder tree |
| `link_service` | Resolving references, backlinks, the reference graph |
| `export_service` | Markdown and ZIP exports under the export policy |
| `views` | API representations and the page cursor |
| `facade` | The services of one unit of work |
"""

from app.services.notes.access import DELETED_EVENT, EVENT, FOLDER_EVENT
from app.services.notes.export_service import NoteExport, NoteExportService
from app.services.notes.facade import NoteServices
from app.services.notes.folder_service import NoteFolderService
from app.services.notes.link_service import NoteLinkService
from app.services.notes.note_service import NoteService
from app.services.notes.revision_service import NoteRevisionService


__all__ = [
    'DELETED_EVENT',
    'EVENT',
    'FOLDER_EVENT',
    'NoteExport',
    'NoteExportService',
    'NoteFolderService',
    'NoteLinkService',
    'NoteRevisionService',
    'NoteService',
    'NoteServices',
]
