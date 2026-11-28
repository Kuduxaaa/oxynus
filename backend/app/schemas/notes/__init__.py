"""
Research notebook schemas (`docs/guides/notes.md`).
"""

from app.schemas.notes.folder import FolderCreate, FolderRead, FolderUpdate, RevisionRead, RevisionSummary
from app.schemas.notes.note import (
    Backlinks,
    GraphEdge,
    GraphNode,
    NoteCreate,
    NoteGraph,
    NoteLinkRead,
    NotePage,
    NoteRead,
    NoteRef,
    NoteSummary,
    NoteUpdate,
    TemplateRead,
)


__all__ = [
    'Backlinks',
    'FolderCreate',
    'FolderRead',
    'FolderUpdate',
    'GraphEdge',
    'GraphNode',
    'NoteCreate',
    'NoteGraph',
    'NoteLinkRead',
    'NotePage',
    'NoteRead',
    'NoteRef',
    'NoteSummary',
    'NoteUpdate',
    'RevisionRead',
    'RevisionSummary',
    'TemplateRead',
]
