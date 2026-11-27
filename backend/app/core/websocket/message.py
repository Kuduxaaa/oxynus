"""
One captured WebSocket message and its close payload.

A message is what the peers exchanged at the application level: a text
or binary message (its fragments joined) or a single control frame
(close, ping, pong). `fragments` says how many frames carried it.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Optional, Tuple

from app.core.websocket.opcodes import Direction, Opcode


MAX_CLOSE_REASON = 123


@dataclass
class WsMessage:
    """
    A message ready to be stored.

    Attributes:
        seq: Position in the session, from 1, across both directions.
        direction: Sender.
        opcode: First frame's opcode (text, binary, close, ping, pong).
        payload: Kept payload bytes (unmasked, inflated when possible).
        size: Payload length; the inflated length for an inflated message.
        wire_size: Payload bytes on the wire, all fragments.
        truncated: Only the start of the payload was kept.
        masked: The frames were masked (always true for a client).
        compressed: Sent with permessage-deflate.
        inflated: `payload` was inflated; false for a compressed message
            that could not be inflated (it is kept as sent).
        fragments: Frames that carried the message.
        close_code: Status code of a close frame, if it had one.
        close_reason: Reason of a close frame, if it had one.
        observed_at: When the last frame was relayed (UTC).
        release: Returns the payload memory to the capture budget.
    """

    seq:          int
    direction:    Direction
    opcode:       int
    payload:      bytes
    size:         int
    wire_size:    int
    truncated:    bool = False
    masked:       bool = False
    compressed:   bool = False
    inflated:     bool = False
    fragments:    int = 1
    close_code:   Optional[int] = None
    close_reason: Optional[str] = None
    observed_at:  datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    release:      Callable[[], None] = field(default=lambda: None, repr=False)


def parse_close(payload: bytes) -> Tuple[Optional[int], Optional[str]]:
    """
    Status code and reason of a close frame payload.

    Args:
        payload: Close payload (possibly truncated).

    Returns:
        (code, reason); both None for an empty payload, reason None when
        only a code was sent.
    """

    if len(payload) < 2:
        return None, None

    code = int.from_bytes(payload[:2], 'big')
    reason = payload[2:].decode('utf-8', errors='replace')[:MAX_CLOSE_REASON]

    return code, reason or None


def close_payload(code: Optional[int], reason: Optional[str]) -> bytes:
    """
    Close frame payload for a status code and reason.

    Args:
        code: Status code, None for an empty close frame.
        reason: Reason text.

    Returns:
        Payload bytes.
    """

    if code is None:
        return b''

    return int(code).to_bytes(2, 'big') + (reason or '').encode('utf-8')[:MAX_CLOSE_REASON]


def is_control(opcode: int) -> bool:
    """
    Whether an opcode is a control frame (close, ping, pong).
    """

    return opcode >= Opcode.CLOSE
