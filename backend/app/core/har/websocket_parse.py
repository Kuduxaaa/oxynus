"""
Reading WebSocket messages from HAR (`_webSocketMessages`).

Reverses `app.core.har.websocket` and also accepts Chrome's own files
(text data for text messages, base64 for binary). Messages are kept
within the capture limits exactly like captured ones: the body limit per
payload, and the session caps on messages and payload bytes.
"""

import base64
import binascii

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.capture.limits import DEFAULT_WS_MAX_BYTES, DEFAULT_WS_MAX_FRAMES
from app.core.har.body import EntryError
from app.core.har.fields import header
from app.core.websocket import Direction, Opcode, close_payload, parse_close


TYPES = {'send': Direction.CLIENT, 'receive': Direction.SERVER}

ALLOWED_OPCODES = frozenset(int(code) for code in (Opcode.TEXT, Opcode.BINARY, Opcode.CLOSE, Opcode.PING, Opcode.PONG))


@dataclass(frozen=True)
class WsImportLimits:
    """
    Bounds of the messages imported per WebSocket entry, as captured.

    Attributes:
        payload_bytes: Bytes kept per payload (the body limit).
        max_frames: Messages kept per session.
        max_bytes: Payload bytes kept per session.
    """

    payload_bytes: int
    max_frames:    int = DEFAULT_WS_MAX_FRAMES
    max_bytes:     int = DEFAULT_WS_MAX_BYTES


@dataclass(frozen=True)
class ImportedFrame:
    """
    One valid imported message, as a frame row stores it.

    Attributes:
        direction: Sender.
        opcode: Numeric opcode.
        payload: Kept bytes.
        size: Payload length.
        truncated: Only the start is kept.
        observed_at: Message time.
        close_code: Close status code.
        close_reason: Close reason.
        masked: Written as masked by a Phantom export.
        compressed: Written as compressed by a Phantom export.
    """

    direction:    Direction
    opcode:       int
    payload:      bytes
    size:         int
    truncated:    bool
    observed_at:  datetime
    close_code:   Optional[int] = None
    close_reason: Optional[str] = None
    masked:       bool = False
    compressed:   bool = False


def message_bytes(item: Dict[str, Any], opcode: int) -> bytes:
    """
    Payload bytes of an imported message.

    Raises:
        EntryError: The data is not a string.
    """

    data = item.get('data', '')
    phantom = item.get('_phantom') if isinstance(item.get('_phantom'), dict) else {}

    if not isinstance(data, str):
        raise EntryError('a WebSocket message has no text data')

    if opcode == Opcode.TEXT and phantom.get('encoding') != 'base64':
        return data.encode('utf-8', errors='surrogatepass')

    try:
        return base64.b64decode(data, validate=True)

    except (binascii.Error, ValueError):
        return data.encode('utf-8', errors='surrogatepass')


def parse_message(item: Any, payload_limit: int) -> Optional[ImportedFrame]:
    """
    One `_webSocketMessages` item, or None when it is not a message.

    Args:
        item: Raw item.
        payload_limit: Bytes kept per payload.

    Returns:
        ImportedFrame, or None to skip the item.

    Raises:
        EntryError: The data is not a string.
    """

    if not isinstance(item, dict) or item.get('type') not in TYPES:
        return None

    opcode = item.get('opcode')
    moment = item.get('time')

    if isinstance(opcode, bool) or opcode not in ALLOWED_OPCODES:
        return None

    if isinstance(moment, bool) or not isinstance(moment, (int, float)) or not 0 <= moment < 32_503_680_000:
        return None

    phantom = item.get('_phantom') if isinstance(item.get('_phantom'), dict) else {}
    data = message_bytes(item, opcode)

    if opcode == Opcode.CLOSE and not data and isinstance(phantom.get('close_code'), int):
        data = close_payload(phantom['close_code'], phantom.get('close_reason') if isinstance(phantom.get('close_reason'), str) else None)

    code, reason = parse_close(data) if opcode == Opcode.CLOSE else (None, None)
    size = phantom.get('size') if isinstance(phantom.get('size'), int) and phantom['size'] >= len(data) else len(data)

    return ImportedFrame(
        direction    = TYPES[item['type']],
        opcode       = opcode,
        payload      = data[:payload_limit],
        size         = size,
        truncated    = len(data) > payload_limit or phantom.get('truncated') is True or size > len(data),
        observed_at  = datetime.fromtimestamp(moment, timezone.utc),
        close_code   = code,
        close_reason = reason,
        masked       = phantom.get('masked', TYPES[item['type']] == Direction.CLIENT) is True,
        compressed   = phantom.get('compressed') is True,
    )


def parse_messages(raw: Any, payload_limit: int, max_frames: int, max_bytes: int) -> List[ImportedFrame]:
    """
    The messages of an entry, within the capture limits.

    Items that are not messages are skipped; after `max_frames` messages
    the rest are left out, and once `max_bytes` payload bytes are kept
    later payloads are cut (flagged truncated).

    Args:
        raw: The `_webSocketMessages` value.
        payload_limit: Bytes kept per payload (the body limit).
        max_frames: Messages kept per session.
        max_bytes: Payload bytes kept per session.

    Returns:
        Imported frames in file order.

    Raises:
        EntryError: The value is not a list, or a message's data is not
            a string.
    """

    if not isinstance(raw, list):
        raise EntryError('_webSocketMessages is not a list')

    frames: List[ImportedFrame] = []
    room = max_bytes

    for item in raw:
        if len(frames) >= max_frames:
            break

        frame = parse_message(item, payload_limit)

        if frame is None:
            continue

        if len(frame.payload) > room:
            frame = replace(frame, payload=frame.payload[:max(room, 0)], truncated=True)

        room -= len(frame.payload)
        frames.append(frame)

    return frames


def entry_messages(
    entry:       Dict[str, Any],
    status_code: Optional[int],
    headers:     List[List[str]],
    limits:      WsImportLimits,
) -> Optional[List[ImportedFrame]]:
    """
    The messages of a WebSocket entry, None for an HTTP one.

    An entry is a WebSocket session when it carries `_webSocketMessages`
    or is a 101 upgrade to websocket.
    """

    if '_webSocketMessages' in entry:
        return parse_messages(entry['_webSocketMessages'], limits.payload_bytes, limits.max_frames, limits.max_bytes)

    if status_code == 101 and 'websocket' in (header(headers, 'upgrade') or '').lower():
        return []

    return None
