"""
Separators that split imported text into payload items.

A separator is a preset (`newline`, `comma`, `semicolon`, `tab`, `null`)
or a custom delimiter written with escape sequences, so a user can type
`\\r\\n`, `\\t`, `\\0`, `\\x1e` or `\\u2028` into a one-line field.
"""

import re

from typing import Dict, List, Literal, Optional

from app.core.exceptions import InvalidValueError


SeparatorName = Literal['newline', 'comma', 'semicolon', 'tab', 'null', 'custom']

PRESETS: Dict[str, str] = {
    'newline':   '\n',
    'comma':     ',',
    'semicolon': ';',
    'tab':       '\t',
    'null':      '\0',
}

SIMPLE_ESCAPES: Dict[str, str] = {
    'n':  '\n',
    'r':  '\r',
    't':  '\t',
    '0':  '\0',
    '\\': '\\',
}

ESCAPE = re.compile(r'\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|.?)', re.DOTALL)

MAX_DELIMITER_LENGTH = 64


def unescape(text: str) -> str:
    """
    Decode the escape sequences of a custom delimiter.

    Supported: `\\n`, `\\r`, `\\t`, `\\0`, `\\\\`, `\\xHH` and `\\uHHHH`.
    Every other character stands for itself.

    Args:
        text: Delimiter as typed.

    Returns:
        The delimiter's characters.

    Raises:
        InvalidValueError: The text holds an unknown or unfinished escape.
    """

    def replace(match: re.Match) -> str:
        """
        Decode one escape sequence.
        """

        code = match.group(1)

        if code in SIMPLE_ESCAPES:
            return SIMPLE_ESCAPES[code]

        if len(code) > 1 and code[0] in 'xu':
            return chr(int(code[1:], 16))

        raise InvalidValueError(
            f'Unknown escape sequence "\\{code}" in the delimiter',
            details = {'field': 'delimiter', 'supported': ['\\n', '\\r', '\\t', '\\0', '\\\\', '\\xHH', '\\uHHHH']},
        )

    return ESCAPE.sub(replace, text)


def resolve(name: SeparatorName, delimiter: Optional[str] = None) -> str:
    """
    The characters a separator choice splits on.

    Args:
        name: Preset name, or `custom`.
        delimiter: Custom delimiter with escape sequences (for `custom`).

    Returns:
        Separator characters.

    Raises:
        InvalidValueError: `custom` without a usable delimiter.
    """

    if name != 'custom':
        return PRESETS[name]

    if not delimiter:
        raise InvalidValueError('A custom separator needs a delimiter', details={'field': 'delimiter'})

    if len(delimiter) > MAX_DELIMITER_LENGTH:
        raise InvalidValueError(f'The delimiter is longer than {MAX_DELIMITER_LENGTH} characters', details={'field': 'delimiter'})

    value = unescape(delimiter)

    if not value:
        raise InvalidValueError('The delimiter is empty', details={'field': 'delimiter'})

    return value


def split(text: str, separator: str) -> List[str]:
    """
    Split text into items, keeping every value exactly as written.

    The newline separator also accepts Windows line endings: one `\\r`
    before each `\\n` belongs to the line ending, not to the item. A
    trailing separator does not create a final empty item, so a file that
    ends with a newline has no phantom last line. Empty items elsewhere
    are kept (drop them with the `drop_empty` option).

    Args:
        text: Decoded content.
        separator: Separator characters.

    Returns:
        Items in their original order.
    """

    if not text:
        return []

    pieces = text.split(separator)

    if separator == '\n':
        pieces = [piece[:-1] if piece.endswith('\r') else piece for piece in pieces]

    if pieces and pieces[-1] == '':
        pieces.pop()

    return pieces
