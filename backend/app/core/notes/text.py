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

PLAIN_REF = re.compile(r'\[\[([a-z]+):(\d+)(?:\|([^\]\n]+))?\]\]')

PLAIN_LINK = re.compile(r'!?\[([^\]\n]*)\]\([^)\n]*\)')

PLAIN_MARKER = re.compile(r'^[ \t]{0,3}(?:#{1,6}[ \t]+|>[ \t]?|[-*+][ \t]+(?:\[[ xX]\][ \t]+)?|\d{1,9}[.)][ \t]+)')

PLAIN_RULE = re.compile(r'^[ \t]*(?:[-*_][ \t]*){3,}$')

PLAIN_FENCE = re.compile(r'^[ \t]*(?:```|~~~)')

PLAIN_EMPHASIS = re.compile(r'(\*\*|__|\*|_|~~|`+)(?=\S)(.*?\S)\1')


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


def plain_line(line: str) -> str:
    """
    One Markdown line as plain text.

    Args:
        line: A line of the body.

    Returns:
        The line without block markers or emphasis and code marks; links
        keep their text and references show their alias or `kind id`.
    """

    line = PLAIN_REF.sub(lambda match: match.group(3) or f'{match.group(1)} {match.group(2)}', line)
    line = PLAIN_LINK.sub(r'\1', line)
    line = PLAIN_MARKER.sub('', line)

    return PLAIN_EMPHASIS.sub(r'\2', line)


def excerpt(body: str, limit: int = EXCERPT_CHARS) -> str:
    """
    The first characters of a body on one line, as plain text: Markdown
    markers (headings, quotes, lists, tasks, rules, fences) and emphasis
    and code marks are dropped, links keep their text and references show
    their alias or `kind id`.

    Args:
        body: Markdown text (or its stored prefix).
        limit: Most characters returned.

    Returns:
        Whitespace runs collapsed to single spaces.
    """

    lines = [plain_line(line) for line in body[:limit * 3].split('\n') if not (PLAIN_RULE.match(line) or PLAIN_FENCE.match(line))]

    return ' '.join(' '.join(lines).split())[:limit]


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
