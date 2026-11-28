"""
Pure logic of the research notebook (`docs/guides/notes.md`): reference syntax,
Markdown facts, templates, export rendering and agent redaction. No I/O.
"""

from app.core.notes.links import LinkKind, LinkMatch, distinct_links, find_links, mask_code, replace_links
from app.core.notes.templates import TEMPLATES, NoteTemplate, Template
from app.core.notes.text import Tasks, body_size, count_tasks, excerpt, slug


__all__ = [
    'LinkKind',
    'LinkMatch',
    'NoteTemplate',
    'TEMPLATES',
    'Tasks',
    'Template',
    'body_size',
    'count_tasks',
    'distinct_links',
    'excerpt',
    'find_links',
    'mask_code',
    'replace_links',
    'slug',
]
