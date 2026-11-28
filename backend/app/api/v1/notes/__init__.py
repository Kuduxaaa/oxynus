"""
Research notebook endpoints (`docs/guides/notes.md`).

Fixed paths (`/notes/folders`, `/notes/templates`, `/notes/backlinks`,
`/notes/graph`, `/notes/export`) are registered before
`/notes/{note_id}`.
"""

from typing import Tuple

from fastapi import APIRouter

from app.api.v1.notes import catalog, export, folders, notes, revisions


routers: Tuple[APIRouter, ...] = (
    folders.router,
    catalog.router,
    export.router,
    revisions.router,
    notes.router,
)
