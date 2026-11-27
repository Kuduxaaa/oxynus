"""
Rows written for a captured WebSocket session: its summary, created with
the handshake flow, and one row per message.
"""

from typing import Any, Dict

from app.core.websocket import WsMessage, WsSessionCapture
from app.models import WsSession


def frame_row(flow_id: int, message: WsMessage) -> Dict[str, Any]:
    """
    Column values of a captured message.

    Args:
        flow_id: Session flow.
        message: Captured message.

    Returns:
        `ws_frames` values.
    """

    return {
        'flow_id':      flow_id,
        'seq':          message.seq,
        'direction':    message.direction.value,
        'opcode':       int(message.opcode),
        'payload':      message.payload or None,
        'size':         message.size,
        'wire_size':    message.wire_size,
        'truncated':    message.truncated,
        'masked':       message.masked,
        'compressed':   message.compressed,
        'inflated':     message.inflated,
        'fragments':    message.fragments,
        'close_code':   message.close_code,
        'close_reason': message.close_reason,
        'observed_at':  message.observed_at,
    }


def session_row(flow_id: int, capture: WsSessionCapture) -> WsSession:
    """
    The summary row created with the handshake flow.
    """

    return WsSession(
        flow_id    = flow_id,
        extensions = (capture.extensions or '')[:255] or None,
        protocol   = (capture.protocol or '')[:255] or None,
        opened_at  = capture.opened_at,
    )
