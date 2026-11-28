"""
Notifications from the channel to Claude Code.

The MCP SDK sends responses to requests; the channel's own notifications
(`notifications/claude/channel`, the permission verdict, `tools/list_changed`)
are written to the same stdio write stream as JSON-RPC notifications. They
wait until Claude Code has sent `notifications/initialized`: anything
pushed earlier is held (a bounded number) and sent then, in order.
"""

import sys

from typing import Any, Dict, List, Tuple

import anyio

from mcp.shared.message import SessionMessage
from mcp.types import JSONRPCNotification


CHANNEL = 'notifications/claude/channel'

PERMISSION_REQUEST = 'notifications/claude/channel/permission_request'

PERMISSION = 'notifications/claude/channel/permission'

TOOLS_CHANGED = 'notifications/tools/list_changed'

HELD = 100


def log(text: str) -> None:
    """
    One status line on stderr (Claude Code keeps it in its debug log).
    Never called with message content or a token.
    """

    print(f'phantom channel: {text}', file=sys.stderr, flush=True)


class Outbox:
    """
    The channel's writer.

    Attributes:
        write_stream: The stdio write stream of the MCP connection.
        ready: Set once the client is initialized.
    """

    def __init__(self, write_stream: Any):
        self.write_stream = write_stream
        self.ready = anyio.Event()
        self.held: List[Tuple[str, Dict[str, Any]]] = []
        self.lock = anyio.Lock()

    async def notify(self, method: str, params: Dict[str, Any]) -> None:
        """
        Send a notification now, or hold it until the client is ready.
        """

        async with self.lock:
            if not self.ready.is_set():
                if len(self.held) < HELD:
                    self.held.append((method, params))

                return

            await self.write(method, params)

    async def write(self, method: str, params: Dict[str, Any]) -> None:
        """
        Write one JSON-RPC notification.
        """

        await self.write_stream.send(SessionMessage(JSONRPCNotification(jsonrpc='2.0', method=method, params=params)))

    async def initialized(self) -> None:
        """
        The client is ready: send what was held.
        """

        async with self.lock:
            for method, params in self.held:
                await self.write(method, params)

            self.held.clear()
            self.ready.set()

    async def channel(self, params: Dict[str, Any]) -> None:
        """
        Push one channel event into the session.
        """

        await self.notify(CHANNEL, params)
