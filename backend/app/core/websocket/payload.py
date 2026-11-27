"""
Payload bytes as text or base64, for every reader (REST, MCP, exports).

A payload is returned as text when its bytes are valid UTF-8, whatever
its opcode (a binary frame carrying JSON reads as JSON); anything else is
base64. A payload cut by a limit may end inside a multi-byte character,
so a partial payload is decoded leniently at its end.
"""

import base64
import codecs

from dataclasses import dataclass
from typing import Literal, Optional


Encoding = Literal['utf-8', 'base64']


@dataclass(frozen=True)
class PayloadView:
    """
    A payload prepared for reading.

    Attributes:
        encoding: Representation of `content`.
        content: Text or base64.
        kind: 'text' when UTF-8, else 'binary'.
    """

    encoding: Encoding
    content:  str
    kind:     Literal['text', 'binary']


def as_text(data: bytes, partial: bool) -> Optional[str]:
    """
    Decode a payload as UTF-8.

    Args:
        data: Payload bytes.
        partial: The bytes may end inside a character.

    Returns:
        Text, or None when the bytes are not UTF-8.
    """

    try:
        if partial:
            return codecs.getincrementaldecoder('utf-8')().decode(data, final=False)

        return data.decode('utf-8')

    except UnicodeDecodeError:
        return None


def view(data: Optional[bytes], partial: bool = False) -> PayloadView:
    """
    A payload as text or base64.

    Args:
        data: Payload bytes, None for none.
        partial: The bytes are the start of a longer payload.

    Returns:
        PayloadView.
    """

    data = data or b''
    text = as_text(data, partial)

    if text is not None:
        return PayloadView('utf-8', text, 'text')

    return PayloadView('base64', base64.b64encode(data).decode('ascii'), 'binary')


def preview(data: Optional[bytes], limit: int, truncated: bool) -> tuple[PayloadView, bool]:
    """
    The start of a payload for a list.

    Args:
        data: Stored payload bytes.
        limit: Bytes shown at most.
        truncated: Storage kept only the start of the payload.

    Returns:
        (view, clipped) where clipped says the list cut the payload.
    """

    data = data or b''
    clipped = len(data) > limit

    return view(data[:limit], partial=clipped or truncated), clipped
