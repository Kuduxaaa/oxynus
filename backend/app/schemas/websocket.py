"""
WebSocket session and frame schemas (`docs/guides/proxy/websocket.md`).
"""

from typing import List, Literal, Optional

from app.schemas.common import ReadSchema, UTCDateTime


FrameDirection = Literal['client', 'server']

FrameOpcode = Literal['text', 'binary', 'close', 'ping', 'pong']


class WsSessionSummary(ReadSchema):
    """
    Summary of a WebSocket session, carried by its handshake flow.

    Attributes:
        client_frames: Messages recorded from the client.
        server_frames: Messages recorded from the server.
        client_bytes: Payload bytes the client sent (recorded or not).
        server_bytes: Payload bytes the server sent (recorded or not).
        stored_bytes: Payload bytes stored.
        dropped_frames: Messages relayed but not recorded.
        extensions: Negotiated extensions.
        protocol: Negotiated subprotocol.
        opened_at: When the upgrade completed.
        closed_at: When the connection ended; null while it is open.
        close_code: Code of the first close frame.
        close_reason: Reason of the first close frame.
        closed_by: Who sent the first close frame.
        error: Why frame capture stopped early, if it did.
    """

    client_frames:  int = 0
    server_frames:  int = 0
    client_bytes:   int = 0
    server_bytes:   int = 0
    stored_bytes:   int = 0
    dropped_frames: int = 0
    extensions:     Optional[str] = None
    protocol:       Optional[str] = None
    opened_at:      Optional[UTCDateTime] = None
    closed_at:      Optional[UTCDateTime] = None
    close_code:     Optional[int] = None
    close_reason:   Optional[str] = None
    closed_by:      Optional[FrameDirection] = None
    error:          Optional[str] = None


class WsPayload(ReadSchema):
    """
    A frame payload prepared for reading.

    Attributes:
        encoding: 'utf-8' for text, 'base64' for anything else.
        content: The payload in that encoding.
        kind: 'text' when the bytes are UTF-8, else 'binary'.
        bytes: Stored payload bytes.
        clipped: This answer shows only the start of the stored payload.
    """

    encoding: Literal['utf-8', 'base64']
    content:  str
    kind:     Literal['text', 'binary']
    bytes:    int
    clipped:  bool = False


class WsFrameRead(ReadSchema):
    """
    One WebSocket message.

    Attributes:
        seq: Position in the session, from 1, across both directions.
        direction: Sender.
        opcode: Message type.
        size: Payload length (inflated length when inflated).
        wire_size: Payload bytes on the wire.
        truncated: Storage kept only the start of the payload.
        masked: Sent masked.
        compressed: Sent with permessage-deflate.
        inflated: The payload is shown inflated.
        fragments: Frames that carried it.
        close_code: Status code of a close frame.
        close_reason: Reason of a close frame.
        observed_at: When it was relayed.
        payload: Payload (the start of it in a list).
    """

    seq:          int
    direction:    FrameDirection
    opcode:       str
    size:         int
    wire_size:    int
    truncated:    bool
    masked:       bool
    compressed:   bool
    inflated:     bool
    fragments:    int
    close_code:   Optional[int] = None
    close_reason: Optional[str] = None
    observed_at:  UTCDateTime
    payload:      WsPayload


class WsFramePage(ReadSchema):
    """
    One page of a session's frames.

    Attributes:
        flow_id: Handshake flow.
        frames: Frames in sequence order.
        next_after_seq: Cursor for the next page; null on the last page.
    """

    flow_id:        int
    frames:         List[WsFrameRead]
    next_after_seq: Optional[int] = None
