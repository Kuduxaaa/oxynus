"""
WebSocket messages in HAR (`_webSocketMessages`, Chrome's extension).

Each message becomes `{type, time, opcode, data}` with `type` 'send'
(client) or 'receive' (server), `time` in epoch seconds, and `data` as
text for a text message (base64 with `_phantom.encoding` when its bytes
are not UTF-8) and base64 for every other opcode, as Chrome does for
binary messages. `_phantom` keeps what Chrome has no field for. Reading
is `app.core.har.websocket_parse`.
"""

import base64

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.websocket import Direction, Opcode


NAMES = {Direction.CLIENT: 'send', Direction.SERVER: 'receive'}


@dataclass(frozen=True)
class HarMessage:
    """
    One message prepared for writing.

    Attributes:
        direction: Sender.
        opcode: Numeric opcode.
        observed_at: When it was relayed.
        data: Payload bytes as written (redacted and clipped as decided).
        phantom: The message's `_phantom` field.
    """

    direction:   Direction
    opcode:      int
    observed_at: datetime
    data:        bytes
    phantom:     Dict[str, Any] = field(default_factory=dict)


def epoch(moment: datetime) -> float:
    """
    Seconds since the epoch, with milliseconds.
    """

    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)

    return round(moment.timestamp(), 3)


def build_message(message: HarMessage) -> Dict[str, Any]:
    """
    One `_webSocketMessages` item.

    Args:
        message: Prepared message.

    Returns:
        {type, time, opcode, data, _phantom}.
    """

    phantom = dict(message.phantom)
    text: Optional[str] = None

    if message.opcode == Opcode.TEXT:
        try:
            text = message.data.decode('utf-8')

        except UnicodeDecodeError:
            phantom['encoding'] = 'base64'

    return {
        'type':     NAMES[message.direction],
        'time':     epoch(message.observed_at),
        'opcode':   message.opcode,
        'data':     text if text is not None else base64.b64encode(message.data).decode('ascii'),
        '_phantom': phantom,
    }
