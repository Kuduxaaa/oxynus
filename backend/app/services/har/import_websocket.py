"""
Stored values of an imported WebSocket session: its summary row and its
frames, numbered in file order.
"""

from typing import Any, Dict, List, Optional

from app.core.har import ImportedEntry, ImportedFrame
from app.core.websocket import Direction, Opcode


def first_close(frames: List[ImportedFrame]) -> Optional[ImportedFrame]:
    """
    The first close frame of a session, if any.
    """

    return next((frame for frame in frames if frame.opcode == Opcode.CLOSE), None)


def session_values(flow_id: int, entry: ImportedEntry) -> Dict[str, Any]:
    """
    `ws_sessions` values of an imported session.

    Args:
        flow_id: Stored handshake flow.
        entry: Imported entry with its messages.

    Returns:
        Column values.
    """

    frames = entry.websocket or []
    close = first_close(frames)

    def side(direction: Direction) -> List[ImportedFrame]:
        """
        Frames of one direction.
        """

        return [frame for frame in frames if frame.direction == direction]

    return {
        'flow_id':       flow_id,
        'client_frames': len(side(Direction.CLIENT)),
        'server_frames': len(side(Direction.SERVER)),
        'client_bytes':  sum(frame.size for frame in side(Direction.CLIENT)),
        'server_bytes':  sum(frame.size for frame in side(Direction.SERVER)),
        'stored_bytes':  sum(len(frame.payload) for frame in frames),
        'opened_at':     entry.started_at,
        'closed_at':     frames[-1].observed_at if close is not None else None,
        'close_code':    close.close_code if close is not None else None,
        'close_reason':  close.close_reason if close is not None else None,
        'closed_by':     close.direction.value if close is not None else None,
    }


def frame_rows(flow_id: int, frames: List[ImportedFrame]) -> List[Dict[str, Any]]:
    """
    `ws_frames` values of imported messages.

    Args:
        flow_id: Stored handshake flow.
        frames: Messages in file order.

    Returns:
        Rows numbered from 1.
    """

    return [
        {
            'flow_id':      flow_id,
            'seq':          seq,
            'direction':    frame.direction.value,
            'opcode':       frame.opcode,
            'payload':      frame.payload or None,
            'size':         frame.size,
            'wire_size':    frame.size,
            'truncated':    frame.truncated,
            'masked':       frame.masked,
            'compressed':   frame.compressed,
            'inflated':     frame.compressed,
            'fragments':    1,
            'close_code':   frame.close_code,
            'close_reason': frame.close_reason,
            'observed_at':  frame.observed_at,
        }
        for seq, frame in enumerate(frames, start=1)
    ]
