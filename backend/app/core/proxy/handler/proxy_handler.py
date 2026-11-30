"""
Forward intercepting proxy handler.

Handles three kinds of client requests:

- absolute-form HTTP requests, forwarded with aiohttp (`plain`);
- CONNECT, answered with a man-in-the-middle TLS tunnel using a certificate
  generated for the requested host (`connect`), then relayed as HTTP/1.1
  (`tunnel`, `tunnel_hold`);
- WebSocket upgrades, relayed in both directions (`websocket`).

Every finished HTTP exchange is handed to an optional FlowSink for capture
(`capture_hooks`); a WebSocket handshake opens a session capture on a sink
that records frames (`ws_capture`, `app.core.proxy.ws_sink`). The handler
has no knowledge of storage or vaults.

With an optional Interceptor, a request can be held before it is sent
upstream and a response before it is returned to the client. Holding reads
the body ahead, up to the body limit; a larger body is held with its first
part only, is not editable and is relayed in its original framing after
the decision. A held exchange suspends only the task relaying its own
connection.

Upstream TLS certificates are checked under the policy returned by `tls`
(verified by default, see `app.core.tls`).

A request aimed at the proxy itself is answered locally and never
forwarded (`own_page`), so it cannot loop back into the proxy. While the
user has chosen an exposed address, other machines must authenticate
(`access`).
"""

import asyncio

from aiohttp import web, ClientSession, TCPConnector

from app.core.proxy.handler.access import refusal
from app.core.proxy.handler.connect import ConnectMixin, parse_connect_target
from app.core.proxy.handler.own_page import OWN_NAME, is_own_target, own_response, own_url_target
from app.core.proxy.handler.plain import PlainHTTPMixin, target_url
from app.core.proxy.handler.own_tls import OwnTLSMixin
from app.core.proxy.handler.tunnel import TunnelMixin
from app.core.proxy.handler.websocket import WebSocketMixin
from app.core.proxy.transport import is_websocket_upgrade


class ProxyHandler(PlainHTTPMixin, ConnectMixin, TunnelMixin, WebSocketMixin, OwnTLSMixin):
    """
    Forward intercepting proxy with MITM TLS support.

    Uses web.Server (raw handler) instead of web.Application routing because
    aiohttp's router strips absolute URIs and cannot handle CONNECT
    authority-form requests.
    """

    async def start(self) -> None:
        """
        Create the upstream HTTP session.

        The connector itself does not verify; each request passes the SSL
        context chosen by the upstream TLS policy for its host.
        """

        self._stopping = asyncio.Event()
        connector = TCPConnector(ssl=False, force_close=True)

        self._session = ClientSession(
            connector       = connector,
            auto_decompress = False,
        )

    def end_websockets(self) -> None:
        """
        End the open WebSocket relays of the plain path with `1001 Going
        Away`, before the listener waits for its handlers to finish.
        """

        self._stopping.set()

    async def stop(self) -> None:
        """
        Close the upstream HTTP session.
        """

        if self._session:
            await self._session.close()

    async def handle(self, request: web.BaseRequest) -> web.StreamResponse:
        """
        Dispatch a client request.

        Args:
            request: Raw aiohttp request.

        Returns:
            Response sent to the client.
        """

        refused = refusal(request, self._settings.credential)

        if refused is not None:
            return refused

        if request.method == 'CONNECT':
            host, port = parse_connect_target(request)

            if host.strip('[]').lower() == OWN_NAME and port == 443:
                return await self._serve_own_tls(request)

            if is_own_target(host, port, self._settings):
                return web.Response(status=400, text='Phantom\'s proxy does not tunnel to itself. Open http://phantom/ for the CA certificate.\n')

            return await self._handle_connect(request)

        own = own_url_target(target_url(request), self._settings)

        if own is not None:
            return own_response(own, self._settings, self._certs)

        if is_websocket_upgrade(request):
            return await self._handle_websocket(request)

        return await self._handle_http(request)
