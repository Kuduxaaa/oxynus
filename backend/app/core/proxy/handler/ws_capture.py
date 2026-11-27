"""
WebSocket session capture shared by the tunnel and the plain path.

After a `101 Switching Protocols` that completes a WebSocket handshake,
the handshake is recorded as a flow of kind `websocket` and, when the sink
records frames (`app.core.proxy.ws_sink`), a session capture is opened.
Inside a tunnel the upgraded bytes are piped untouched while a frame
parser per direction reads a copy of them.
"""

import asyncio

from typing import Optional

from app.core.proxy.capture import CapturedExchange, Headers
from app.core.proxy.framing import header_has
from app.core.proxy.handler.base import logger
from app.core.proxy.handler.capture_hooks import CaptureMixin
from app.core.proxy.handler.wire import pipe
from app.core.proxy.upstream import UpstreamConnection
from app.core.websocket import Direction, FrameParser, WsSessionCapture, negotiated


def header_value(headers: Headers, name: str) -> Optional[str]:
    """
    First value of a header, by lower-case name.
    """

    for key, value in headers:
        if key.lower() == name:
            return value

    return None


def is_websocket_handshake(request_headers: Headers, response_headers: Headers) -> bool:
    """
    Whether a 101 exchange switched to the WebSocket protocol.

    Args:
        request_headers: Upgrade request headers.
        response_headers: 101 response headers.

    Returns:
        True when both sides name the websocket upgrade.
    """

    return header_has(request_headers, 'upgrade', 'websocket') and header_has(response_headers, 'upgrade', 'websocket')


class WsCaptureMixin(CaptureMixin):
    """
    Records WebSocket handshakes and opens their session capture.
    """

    def _open_websocket(self, exchange: CapturedExchange) -> Optional[WsSessionCapture]:
        """
        Record a completed handshake and start capturing its frames.

        Args:
            exchange: The upgrade exchange with its 101 response.

        Returns:
            Session capture to feed, or None when frames are not recorded.
        """

        exchange.kind = 'websocket'
        opener = getattr(self._sink, 'open_websocket', None)

        if opener is None:
            self._emit(exchange)

            return None

        exchange.finish()

        try:
            return opener(
                exchange,
                extensions = header_value(exchange.response_headers, 'sec-websocket-extensions'),
                protocol   = header_value(exchange.response_headers, 'sec-websocket-protocol'),
            )

        except Exception:
            exchange.release()
            logger.exception('Flow sink rejected a WebSocket session')

            return None

    async def _relay_upgraded(
        self,
        exchange:      CapturedExchange,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
        upstream:      UpstreamConnection,
    ) -> None:
        """
        Record a protocol switch and pipe the connection until it closes.

        A WebSocket session is parsed frame by frame from a copy of the
        piped bytes; any other protocol is piped without parsing.

        Args:
            exchange: The exchange answered with 101.
            client_reader: Decrypted client stream.
            client_writer: Writer to the client.
            upstream: Connection to the real server.
        """

        if not is_websocket_handshake(exchange.request_headers, exchange.response_headers):
            self._emit(exchange)
            await pipe(client_reader, client_writer, upstream.reader, upstream.writer)

            return

        session = self._open_websocket(exchange)

        if session is None:
            await pipe(client_reader, client_writer, upstream.reader, upstream.writer)

            return

        deflate = negotiated(exchange.response_headers)
        client = FrameParser(session, Direction.CLIENT, deflate)
        server = FrameParser(session, Direction.SERVER, deflate)

        try:
            await pipe(client_reader, client_writer, upstream.reader, upstream.writer, client.feed, server.feed)

        finally:
            client.finish()
            server.finish()
            session.close()
