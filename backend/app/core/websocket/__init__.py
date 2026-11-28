"""
WebSocket capture as pure logic (`docs/guides/proxy/websocket.md`).

| Module | Concern |
|---|---|
| `opcodes` | Opcodes, their names and message directions |
| `buffer` | Bounded payload copy reserving the capture memory budget |
| `message` | A captured message and close payload helpers |
| `session` | Per-session limits, counters and message sequence |
| `parser` | Incremental RFC 6455 frame parser of one relay direction |
| `deflate` | permessage-deflate negotiation and bounded inflation |
| `payload` | Payload bytes as text or base64 for readers |
| `limits` | Fixed bounds of capture, reading and export |

Nothing here touches the network or the database: the proxy feeds bytes
or messages in, and the runtime stores what comes out.
"""

from app.core.websocket.deflate import DeflateParams, negotiated
from app.core.websocket.message import WsMessage, close_payload, parse_close
from app.core.websocket.opcodes import Direction, Opcode, opcode_name, opcode_number
from app.core.websocket.parser import FrameParser
from app.core.websocket.payload import PayloadView, preview, view
from app.core.websocket.session import MessageDraft, WsLimits, WsSessionCapture


__all__ = [
    'DeflateParams',
    'Direction',
    'FrameParser',
    'MessageDraft',
    'Opcode',
    'PayloadView',
    'WsLimits',
    'WsMessage',
    'WsSessionCapture',
    'close_payload',
    'negotiated',
    'opcode_name',
    'opcode_number',
    'parse_close',
    'preview',
    'view',
]
