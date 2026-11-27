"""
Facts read from a note's Markdown: size, task progress, excerpt and a
file name.
"""

import re
import unicodedata

from dataclasses import dataclass

from app.core.notes.limits import EXCERPT_CHARS
from app.core.notes.links import mask_code


TASK = re.compile(r'^[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+\[([ xX])\](?=[ \t]|$)', re.M)

SLUG_STRIP = re.compile(r'[^\w\s-]')

SLUG_SPACE = re.compile(r'[\s_-]+')


@dataclass(frozen=True)
class Tasks:
    """
    Progress of the Markdown task list items (`- [ ]`, `- [x]`) of a
    note, outside code.

    Attributes:
        total: Task items.
        done: Checked items.
    """

    total: int
    done:  int


def body_size(body: str) -> int:
    """
    UTF-8 bytes of a body.
    """

    return len(body.encode('utf-8'))


def count_tasks(body: str) -> Tasks:
    """
    Count the task list items of a body.

    Args:
        body: Markdown text.

    Returns:
        Total and checked items.
    """

    marks = TASK.findall(mask_code(body))

    return Tasks(total=len(marks), done=sum(1 for mark in marks if mark in 'xX'))


def excerpt(body: str, limit: int = EXCERPT_CHARS) -> str:
    """
    The first characters of a body on one line.

    Args:
        body: Markdown text (or its stored prefix).
        limit: Most characters returned.

    Returns:
        Whitespace runs collapsed to single spaces.
    """

    return ' '.join(body[:limit * 2].split())[:limit]


def slug(title: str, fallback: str = 'note') -> str:
    """
    A portable file name stem for a title.

    Args:
        title: Note or folder title.
        fallback: Stem used when nothing printable is left.

    Returns:
        Lower-case words joined by hyphens, at most 80 characters.
    """

    text = unicodedata.normalize('NFKC', title)
    text = SLUG_STRIP.sub('', text).strip().lower()
    text = SLUG_SPACE.sub('-', text).strip('-')

    return text[:80].strip('-') or fallback
