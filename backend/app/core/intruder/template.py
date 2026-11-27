"""
Request templates with marked insertion points.

A template is a raw HTTP request in which each insertion point is the
text between two `§` markers: `GET /item?id=§42§ HTTP/1.1`. The marked
text is the position's base value, sent whenever the strategy leaves
that position alone (sniper), and an empty pair `§§` is a pure insertion
point. Positions are named by their order: `1`, `2`, ...

A literal `§` is written `\\§`. Backslashes are literal everywhere,
except in a run that ends at a `§`: there every pair `\\\\` stands for one
backslash, and an odd backslash left over escapes the `§`. So `a\\b` is
`a\\b`, `\\§` is a literal `§`, and `\\\\§` is a backslash followed by a
marker. `mark` and `escape` write templates that parse back to exactly
the given text and positions.

Spans are byte offsets into the UTF-8 encoding of the clean text (the
template without markers), which is what `render` substitutes into.
"""

from dataclasses import dataclass
from functools import cached_property
from typing import List, Mapping, Tuple

from app.core.intruder.limits import MAX_POSITIONS


MARK = '§'

ESCAPE = '\\'

MARK_BYTES = len(MARK.encode('utf-8'))


class TemplateError(ValueError):
    """
    Raised when a template cannot be parsed.

    Attributes:
        message: Human readable explanation.
        offset: Character offset in the marked template.
    """

    def __init__(self, message: str, offset: int):
        super().__init__(f'{message} (character {offset})')

        self.message = message
        self.offset = offset


@dataclass(frozen=True)
class Position:
    """
    One insertion point.

    Attributes:
        name: Position name (`1`, `2`, ...).
        start: First byte of the base value in the clean text.
        end: Byte after the base value.
        base: The marked text, sent when the position gets no payload.
    """

    name:  str
    start: int
    end:   int
    base:  str


@dataclass(frozen=True)
class Template:
    """
    A parsed template.

    Attributes:
        text: The request without markers, escapes resolved.
        positions: Insertion points in order.
    """

    text:      str
    positions: Tuple[Position, ...]

    @cached_property
    def data(self) -> bytes:
        """
        The clean text as UTF-8 bytes.
        """

        return self.text.encode('utf-8')

    @property
    def names(self) -> Tuple[str, ...]:
        """
        Position names in order.
        """

        return tuple(position.name for position in self.positions)


def parse_template(marked: str) -> Template:
    """
    Parse a marked template.

    Args:
        marked: Raw request with `§` markers.

    Returns:
        The clean text and its positions.

    Raises:
        TemplateError: A marker is not closed or there are more than
            MAX_POSITIONS positions.
    """

    out: List[str] = []
    positions: List[Position] = []
    size = 0
    opened = -1
    opened_at = 0
    opened_out = 0
    index = 0

    while index < len(marked):
        char = marked[index]

        if char == ESCAPE:
            end = index

            while end < len(marked) and marked[end] == ESCAPE:
                end += 1

            run = end - index

            if end < len(marked) and marked[end] == MARK:
                out.append(ESCAPE * (run // 2))
                size += run // 2

                if run % 2:
                    out.append(MARK)
                    size += MARK_BYTES
                    end += 1

                index = end

                continue

            out.append(ESCAPE * run)
            size += run
            index = end

            continue

        if char == MARK:
            if opened < 0:
                opened, opened_at, opened_out = size, index, len(out)

            else:
                if len(positions) >= MAX_POSITIONS:
                    raise TemplateError(f'A template may have at most {MAX_POSITIONS} positions', index)

                name = str(len(positions) + 1)
                positions.append(Position(name, opened, size, ''.join(out[opened_out:])))
                opened = -1

            index += 1

            continue

        out.append(char)
        size += len(char.encode('utf-8'))
        index += 1

    if opened >= 0:
        raise TemplateError('Unclosed position marker', opened_at)

    return Template(''.join(out), tuple(positions))


def render(template: Template, values: Mapping[str, str]) -> bytes:
    """
    Substitute payloads into a template.

    Args:
        template: Parsed template.
        values: Payload per position name; a position without one keeps
            its base value.

    Returns:
        The request bytes.
    """

    data = template.data
    pieces: List[bytes] = []
    last = 0

    for position in template.positions:
        pieces.append(data[last:position.start])

        if position.name in values:
            pieces.append(values[position.name].encode('utf-8'))

        else:
            pieces.append(data[position.start:position.end])

        last = position.end

    pieces.append(data[last:])

    return b''.join(pieces)
