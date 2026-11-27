"""
The WebSocket part of a HAR entry: messages and the session summary.

Payloads pass through `frame_payload`, the same function the frame API
and the JSON lines export use, so a redacted HAR masks exactly what a
redacted frame export masks. An MCP export clips each payload.
"""

from typing import Any, Dict, List, Optional

from app.core.har.websocket import HarMessage, build_message
from app.core.redaction import redact_text
from app.core.websocket import Direction
from app.models import WsFrame, WsSession
from app.services.websocket.frame_views import close_reason, frame_payload


def har_messages(frames: List[WsFrame], redact: bool, clip: Optional[int]) -> List[Dict[str, Any]]:
    """
    `_webSocketMessages` of a session.

    Args:
        frames: Stored frames in sequence order.
        redact: Mask credentials.
        clip: Bytes kept per payload (MCP), None for all.

    Returns:
        HAR message items.
    """

    items: List[Dict[str, Any]] = []

    for frame in frames:
        data = frame_payload(frame, redact)
        clipped = clip is not None and len(data) > clip

        phantom: Dict[str, Any] = {
            'seq':          frame.seq,
            'size':         frame.size,
            'wire_size':    frame.wire_size,
            'truncated':    frame.truncated,
            'masked':       frame.masked,
            'compressed':   frame.compressed,
            'inflated':     frame.inflated,
            'fragments':    frame.fragments,
            'close_code':   frame.close_code,
            'close_reason': close_reason(frame, redact),
        }

        if clipped:
            phantom['clipped'] = True

        items.append(build_message(HarMessage(
            direction   = Direction(frame.direction),
            opcode      = frame.opcode,
            observed_at = frame.observed_at,
            data        = data[:clip] if clipped else data,
            phantom     = phantom,
        )))

    return items


def session_fields(session: Optional[WsSession], written: int, redact: bool) -> Dict[str, Any]:
    """
    The `_phantom.websocket` summary of a session.

    Args:
        session: Stored summary, if any.
        written: Messages written to this entry.
        redact: Mask credentials in the close reason.

    Returns:
        Summary fields, with `messages_written`.
    """

    if session is None:
        return {'messages_written': written}

    reason = session.close_reason

    return {
        'client_frames':    session.client_frames,
        'server_frames':    session.server_frames,
        'client_bytes':     session.client_bytes,
        'server_bytes':     session.server_bytes,
        'dropped_frames':   session.dropped_frames,
        'extensions':       session.extensions,
        'protocol':         session.protocol,
        'close_code':       session.close_code,
        'close_reason':     redact_text(reason) if reason and redact else reason,
        'closed_by':        session.closed_by,
        'messages_written': written,
        'messages_total':   session.client_frames + session.server_frames,
    }

