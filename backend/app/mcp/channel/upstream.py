"""
Phantom's own MCP tools, relayed through the channel.

One registration in Claude Code gives both the live channel and every
Phantom tool: the channel keeps an MCP client to the backend's endpoint
and forwards tool listings and calls unchanged, like the plain stdio
bridge (`app.mcp.bridge`). It connects with the handshake protocol and
Claude Code's client name, so Phantom files the tools and the channel
under one agent. When the backend is unreachable or MCP is turned off,
the channel still starts with its own tools and reconnects in the
background, then tells Claude Code the tool list changed.
"""

from typing import Any, Awaitable, Callable, Optional

import anyio

from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared._httpx_utils import create_mcp_http_client
from mcp.types import CallToolResult, Implementation, ListToolsResult

from app.mcp.bridge import auth_headers
from app.mcp.channel.config import ChannelConfig
from app.mcp.channel.outbox import log


class Upstream:
    """
    The relayed MCP connection.

    Attributes:
        config: Channel configuration.
        on_change: Called when the tool list changes (connected, lost).
        client: The connected client, or None.
        instructions: The backend's server instructions, once connected.
        attempted: Set after the first connection attempt.
    """

    def __init__(self, config: ChannelConfig, on_change: Callable[[], Awaitable[None]]):
        self.config = config
        self.on_change = on_change
        self.client: Optional[Client] = None
        self.instructions: Optional[str] = None
        self.attempted = anyio.Event()
        self.lost = anyio.Event()

    def connector(self) -> Client:
        """
        A new client for the backend endpoint.
        """

        transport = streamable_http_client(self.config.mcp_url, http_client=create_mcp_http_client(headers=auth_headers(self.config.token)))

        return Client(transport, cache=None, mode='legacy', client_info=Implementation(name=self.config.client_name, version='1.0'))

    async def run(self) -> None:
        """
        Stay connected until cancelled, reconnecting with backoff.
        """

        delay = 2.0

        while True:
            try:
                async with self.connector() as client:
                    self.client, self.instructions, self.lost = client, client.instructions, anyio.Event()
                    self.attempted.set()
                    delay = 2.0

                    log('Phantom tools connected')
                    await self.on_change()
                    await self.lost.wait()

            except Exception as error:
                log(f'Phantom tools unavailable ({type(error).__name__}); retrying in {int(delay)} s')

            finally:
                had_client, self.client = self.client is not None, None
                self.attempted.set()

            if had_client:
                await self.on_change()

            await anyio.sleep(delay)
            delay = min(delay * 2, 60.0)

    async def list_tools(self, cursor: Optional[str]) -> Optional[ListToolsResult]:
        """
        The backend's tools, or None while disconnected.
        """

        client = self.client

        if client is None:
            return None

        try:
            return await client.list_tools(cursor=cursor)

        except Exception:
            self.lost.set()

            return None

    async def call_tool(self, name: str, arguments: Any) -> Optional[CallToolResult]:
        """
        Forward a call; None while disconnected or when the call could not
        reach the backend.
        """

        client = self.client

        if client is None:
            return None

        try:
            return await client.call_tool(name, arguments or {})

        except Exception:
            self.lost.set()

            return None
