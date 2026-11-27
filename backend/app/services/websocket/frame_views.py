"""
Stored frames shaped for readers: the API, exports and HAR.

Pure mapping. A redacted view masks credentials in the payload (JSON
payloads field by field, text and binary payloads by format, through the
shared redactor) and in the close reason; redaction runs on the whole
stored payload before any clipping, so a secret that crosses the cut is
still masked.
"""

from typing import Any, Dict, Optional

from app.core.redaction import redact_bytes, redact_text
from app.core.websocket import opcode_name, preview, view
from app.models import WsFrame
from app.schemas.websocket import WsFrameRead, WsPayload


def frame_payload(frame: WsFrame, redact: bool) -> bytes:
    """
    The payload bytes a reader gets.

    Args:
        frame: Stored frame.
        redact: Mask credentials.

    Returns:
        Stored bytes, or their redacted copy.
    """

    data = frame.payload or b''

    return redact_bytes(data) if redact and data else data


def close_reason(frame: WsFrame, redact: bool) -> Optional[str]:
    """
    The close reason a reader gets.
    """

    if frame.close_reason and redact:
        return redact_text(frame.close_reason)

    return frame.close_reason


def frame_read(frame: WsFrame, limit: Optional[int] = None, redact: bool = False) -> WsFrameRead:
    """
    A stored frame as the API returns it.

    Args:
        frame: Stored frame.
        limit: Payload bytes shown at most (a list); None for all.
        redact: Mask credentials (MCP policy).

    Returns:
        WsFrameRead.
    """

    data = frame_payload(frame, redact)

    if limit is None:
        shown, clipped = view(data, partial=frame.truncated), False

    else:
        shown, clipped = preview(data, limit, frame.truncated)

    return WsFrameRead(
        seq          = frame.seq,
        direction    = frame.direction,
        opcode       = opcode_name(frame.opcode),
        size         = frame.size,
        wire_size    = frame.wire_size,
        truncated    = frame.truncated,
        masked       = frame.masked,
        compressed   = frame.compressed,
        inflated     = frame.inflated,
        fragments    = frame.fragments,
        close_code   = frame.close_code,
        close_reason = close_reason(frame, redact),
        observed_at  = frame.observed_at,
        payload      = WsPayload(
            encoding = shown.encoding,
            content  = shown.content,
            kind     = shown.kind,
            bytes    = len(data),
            clipped  = clipped,
        ),
    )


def export_line(frame: WsFrame, redact: bool) -> Dict[str, Any]:
    """
    One JSON line of a frame export.

    Args:
        frame: Stored frame.
        redact: Mask credentials (export policy).

    Returns:
        JSON-compatible record.
    """

    record = frame_read(frame, redact=redact).model_dump(mode='json')
    payload = record.pop('payload')

    return {**record, 'encoding': payload['encoding'], 'payload': payload['content']}
