"""
Server-Sent Events framing for the Bridge event stream.

A stored event carries its id, so a client reconnecting with
`Last-Event-ID` resumes after it. Ephemeral events (`message.delta`,
`context.updated`) carry no id, which leaves the client's last event id
unchanged. A comment line keeps an idle stream alive.
"""

import json

from typing import Any, Dict, Optional


RETRY_MILLISECONDS = 3000


def frame(event_type: str, data: Dict[str, Any], event_id: Optional[int] = None) -> str:
    """
    One SSE event.

    Args:
        event_type: Bridge event type (the SSE `event` field).
        data: Event object, sent as one line of JSON.
        event_id: Stored event id, None for ephemeral events.

    Returns:
        The encoded frame, ending with a blank line.
    """

    lines = [] if event_id is None else [f'id: {event_id}']
    lines.append(f'event: {event_type}')
    lines.append(f'data: {json.dumps(data, default=str, separators=(",", ":"))}')

    return '\n'.join(lines) + '\n\n'


def comment(text: str = 'keepalive') -> str:
    """
    A comment line, ignored by clients.
    """

    return f': {text}\n\n'


def retry(milliseconds: int = RETRY_MILLISECONDS) -> str:
    """
    The reconnection delay clients should use.
    """

    return f'retry: {milliseconds}\n\n'


def resume_cursor(after: Optional[int], last_event_id: Optional[str]) -> int:
    """
    Where a stream resumes: `Last-Event-ID` wins over `after`, as a
    reconnecting browser sends the header and repeats the original URL.

    Args:
        after: The `after` query parameter.
        last_event_id: The `Last-Event-ID` header.

    Returns:
        The id after which events are sent (0: from the oldest kept).
    """

    if last_event_id and last_event_id.strip().isdigit():
        return int(last_event_id.strip())

    return max(after or 0, 0)
