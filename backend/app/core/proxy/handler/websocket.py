"""
Plain-path WebSocket upgrades (`ws://` and absolute `wss://` targets).

A second connection is opened upstream with `ws_connect` (under the
upstream TLS policy for `wss://`) before the client's upgrade is
answered, so a refused or failed upstream handshake reaches the client as
a 502 and is recorded with its reason. A completed handshake is recorded
as a flow of kind `websocket` carrying the client's request and the
server's 101 response; its messages are relayed and captured at message
level (`app.core.proxy.transport.websocket`).
"""

from typing import Optional, Tuple
from urllib.parse import urlsplit

import aiohttp

from aiohttp import web
from multidict import CIMultiDict

from app.core.proxy.capture import CapturedExchange, header_pairs
from app.core.proxy.errors import bad_gateway, bad_request
from app.core.proxy.handler.base import logger
from app.core.proxy.handler.plain import target_url
from app.core.proxy.handler.ws_capture import WsCaptureMixin
from app.core.proxy.headers import strip_hop_by_hop
from app.core.proxy.transport import tunnel
from app.core.tls import tls_failure_message


def upstream_headers(request: web.BaseRequest) -> Tuple[CIMultiDict, Tuple[str, ...]]:
    """
    Headers and subprotocols for the upstream handshake.

    The handshake's own headers (key, version, extensions, protocols) are
    left to `ws_connect`, which negotiates them with the server.

    Args:
        request: The client's upgrade request.

    Returns:
        (headers, offered subprotocols).
    """

    headers = strip_hop_by_hop(request.headers)
    offered = request.headers.get('Sec-WebSocket-Protocol', '')

    for name in list(headers.keys()):
        if name.lower().startswith('sec-websocket-'):
            headers.popall(name, None)

    return headers, tuple(item.strip() for item in offered.split(',') if item.strip())


class WebSocketMixin(WsCaptureMixin):
    """
    WebSocket relay and capture on the plain proxy path.
    """

    async def _handle_websocket(self, request: web.BaseRequest) -> web.StreamResponse:
        """
        Relay a WebSocket connection to the upstream server.

        Args:
            request: Upgrade request.

        Returns:
            WebSocket response used for the client side, or a 400/502.
        """

        url = target_url(request)

        if url is None:
            return bad_request('WebSocket upgrade without an absolute target')

        ws_url = url.replace('http://', 'ws://', 1).replace('https://', 'wss://', 1)
        host = urlsplit(ws_url).hostname or ''
        headers, protocols = upstream_headers(request)
        version = f'HTTP/{request.version.major}.{request.version.minor}'
        exchange = self._new_exchange('GET', url, header_pairs(request.headers.items()), version)

        try:
            upstream_ws = await self._session.ws_connect(
                **self._via_http(host),
                url       = ws_url,
                headers   = headers,
                protocols = protocols,
                ssl       = self._upstream_context(host),
                autoping  = False,
                autoclose = False,
            )

        except Exception as error:
            reason = self._handshake_failure(exchange, error, host)
            logger.info('WebSocket upstream connect failed for %s: %s', ws_url, reason)
            self._emit(exchange, reason)

            return bad_gateway(reason)

        response = getattr(upstream_ws, '_response', None)
        exchange.status_code = response.status if response is not None else 101
        exchange.response_headers = header_pairs(response.headers.items()) if response is not None else []

        client_ws = web.WebSocketResponse(
            protocols = (upstream_ws.protocol,) if upstream_ws.protocol else (),
            autoping  = False,
            autoclose = False,
        )

        await client_ws.prepare(request)

        session = self._open_websocket(exchange)

        try:
            await tunnel(client_ws, upstream_ws, session, self._stopping)

        finally:
            for ws in (upstream_ws, client_ws):
                try:
                    await ws.close()

                except Exception:
                    pass

            if session is not None:
                session.close()

        return client_ws

    @staticmethod
    def _handshake_failure(exchange: CapturedExchange, error: Exception, host: str) -> str:
        """
        Record why the upstream handshake failed.

        A server that answered without upgrading keeps its status and
        headers on the exchange.

        Args:
            exchange: The upgrade exchange.
            error: Raised by `ws_connect`.
            host: Upstream host.

        Returns:
            The failure reason.
        """

        if isinstance(error, aiohttp.WSServerHandshakeError):
            exchange.status_code = error.status or None
            exchange.response_headers = header_pairs(error.headers.items()) if error.headers else []

            return f'WebSocket handshake refused by the server: {error.status} {error.message}'

        failure: Optional[str] = tls_failure_message(error, host)

        return failure or f'{error.__class__.__name__}: {error}'
