"""
Field types shared by the note schemas.
"""

import re

from typing import Annotated, List

from pydantic import AfterValidator, Field, StringConstraints

from app.core.notes.limits import MAX_BODY_BYTES, MAX_FOLDER_NAME_CHARS, MAX_TAGS_PER_NOTE, MAX_TITLE_CHARS


TITLE_PATTERN = re.compile(r'^[^\x00-\x1f\x7f]+$')

FOLDER_PATTERN = re.compile(r'^[^\x00-\x1f\x7f/\\]+$')


def _title(value: str) -> str:
    """
    Check a title: one line, no control characters.

    Raises:
        ValueError: The title has a control character or line break.
    """

    if not TITLE_PATTERN.match(value):
        raise ValueError('Titles are one line without control characters')

    return value


def _folder_name(value: str) -> str:
    """
    Check a folder name: no control characters or slashes, and not `.` or
    `..`, so names stay valid path segments in exports.

    Raises:
        ValueError: The name cannot be a folder name.
    """

    if not FOLDER_PATTERN.match(value) or value in ('.', '..'):
        raise ValueError('Folder names cannot contain control characters or slashes, or be "." or ".."')

    return value


def _unique(ids: List[int]) -> List[int]:
    """
    Drop repeated ids, keeping the first occurrence.
    """

    return list(dict.fromkeys(ids))


NoteTitle = Annotated[str, StringConstraints(min_length=1, max_length=MAX_TITLE_CHARS), AfterValidator(_title)]

NoteBody = Annotated[str, StringConstraints(max_length=MAX_BODY_BYTES, strip_whitespace=False)]
"""
Markdown kept exactly as written. The byte bound (1 MiB of UTF-8) is
checked by the service, which also sees appended text.
"""

FolderName = Annotated[str, StringConstraints(min_length=1, max_length=MAX_FOLDER_NAME_CHARS), AfterValidator(_folder_name)]

NoteTagIds = Annotated[List[int], Field(max_length=MAX_TAGS_PER_NOTE), AfterValidator(_unique)]
