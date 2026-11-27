"""
Upstream connection of a CONNECT tunnel.

A tunnel can sit idle for a long time, for example while one of its
requests is held in intercept, and servers close idle keep-alive
connections. The connection is therefore reopened before a request is
written when the server has already closed its side.
"""

import asyncio
import logging
import ssl

from typing import Optional


logger = logging.getLogger('ph-proxy.upstream')


class UpstreamConnection:
    """
    TLS connection to the real server behind a tunnel.

    Attributes:
        host: Server host.
        port: Server port.
        reader: Stream from the server.
        writer: Writer to the server.
    """

    def __init__(
        self,
        host:    str,
        port:    int,
        ssl_ctx: ssl.SSLContext,
        timeout: float,
    ):
        self.host = host
        self.port = port

        self._ssl_ctx = ssl_ctx
        self._timeout = timeout

        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None

    async def open(self) -> None:
        """
        Connect to the server.

        Raises:
            asyncio.TimeoutError: If the connect timeout expires.
            OSError: If the connection or the TLS handshake fails.
        """

        self.reader, self.writer = await asyncio.wait_for(
            asyncio.open_connection(self.host, self.port, ssl=self._ssl_ctx, server_hostname=self.host),
            timeout=self._timeout,
        )

    async def ensure_open(self) -> None:
        """
        Reconnect when the server closed the connection.

        Raises:
            asyncio.TimeoutError: If reconnecting times out.
            OSError: If reconnecting fails.
        """

        if self.reader is not None and not self.reader.at_eof():
            return

        logger.info('Upstream %s:%d closed the connection; reconnecting', self.host, self.port)

        self.close()
        await self.open()

    def close(self) -> None:
        """
        Close the connection, ignoring errors.
        """

        if self.writer is None:
            return

        try:
            self.writer.close()

        except Exception:
            pass
