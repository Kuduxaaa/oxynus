"""
RFC 6455 opcodes and message directions.

Stored frames keep the numeric opcode (HAR's `_webSocketMessages` uses the
same numbers); the API names them.
"""

import enum

from typing import Dict, Optional


class Direction(str, enum.Enum):
    """
    Which peer sent a message.

    CLIENT messages went from the browser to the server, SERVER messages
    from the server to the browser.
    """

    CLIENT = 'client'
    SERVER = 'server'


class Opcode(enum.IntEnum):
    """
    Frame opcodes defined by RFC 6455.
    """

    CONTINUATION = 0
    TEXT         = 1
    BINARY       = 2
    CLOSE        = 8
    PING         = 9
    PONG         = 10


OPCODE_NAMES: Dict[int, str] = {
    Opcode.TEXT:   'text',
    Opcode.BINARY: 'binary',
    Opcode.CLOSE:  'close',
    Opcode.PING:   'ping',
    Opcode.PONG:   'pong',
}

OPCODES_BY_NAME: Dict[str, int] = {name: int(code) for code, name in OPCODE_NAMES.items()}

DATA_OPCODES = frozenset({Opcode.TEXT, Opcode.BINARY})

CONTROL_OPCODES = frozenset({Opcode.CLOSE, Opcode.PING, Opcode.PONG})


def opcode_name(opcode: int) -> str:
    """
    Name of a stored opcode.

    Args:
        opcode: Numeric opcode.

    Returns:
        'text', 'binary', 'close', 'ping' or 'pong'; `opcode-<n>` for
        anything else.
    """

    return OPCODE_NAMES.get(opcode, f'opcode-{opcode}')


def opcode_number(name: str) -> Optional[int]:
    """
    Numeric opcode of a name.

    Args:
        name: Opcode name.

    Returns:
        The number, or None for an unknown name.
    """

    return OPCODES_BY_NAME.get(name.lower())
