"""
Writing templates: escaping literal text and marking character spans, so
that what is written parses back to exactly the given text and
positions (`app.core.intruder.template`), and the character spans of a
parsed template's positions, for editors.
"""

import re

from typing import List, Sequence, Tuple

from app.core.intruder.template import ESCAPE, MARK, Template


ESCAPABLE = re.compile(r'(\\*)§')

TRAILING_ESCAPES = re.compile(r'(\\+)$')


def escape(text: str, before_marker: bool = False) -> str:
    """
    Escape literal text for a template.

    Args:
        text: Text without markers.
        before_marker: A marker follows the text, so a trailing run of
            backslashes must be doubled.

    Returns:
        Template text that parses back to `text`.
    """

    escaped = ESCAPABLE.sub(lambda match: match.group(1) * 2 + ESCAPE + MARK, text)

    if before_marker:
        escaped = TRAILING_ESCAPES.sub(lambda match: match.group(1) * 2, escaped)

    return escaped


def mark(text: str, spans: Sequence[Tuple[int, int]]) -> str:
    """
    Write a template that marks character spans of a clean text.

    Args:
        text: Clean request text.
        spans: (start, end) character offsets, non-overlapping.

    Returns:
        The marked template.

    Raises:
        ValueError: Spans overlap or fall outside the text.
    """

    pieces: List[str] = []
    last = 0

    for start, end in sorted(spans):
        if start < last or end < start or end > len(text):
            raise ValueError('Position spans overlap or fall outside the text')

        pieces.append(escape(text[last:start], before_marker=True))
        pieces.append(MARK + escape(text[start:end], before_marker=True) + MARK)
        last = end

    pieces.append(escape(text[last:]))

    return ''.join(pieces)


def char_spans(template: Template) -> List[Tuple[int, int]]:
    """
    Character spans of a template's positions in its clean text.

    Args:
        template: Parsed template.

    Returns:
        (start, end) character offsets, in position order.
    """

    data = template.data

    return [
        (len(data[:position.start].decode('utf-8')), len(data[:position.end].decode('utf-8')))
        for position in template.positions
    ]
