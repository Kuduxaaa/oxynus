"""
Plain-path WebSocket upgrades (`ws://` and absolute `wss://` targets).

The upgrade is answered by aiohttp and a second connection is opened
upstream with `ws_connect`, under the upstream TLS policy for `wss://`.
Messages are relayed until either side closes; nothing is captured.
"""

from urllib.parse import urlsplit

from aiohttp import web

from app.core.proxy.handler.base import HandlerBase, logger
from app.core.proxy.handler.plain import target_url
from app.core.proxy.headers import strip_hop_by_hop
from app.core.proxy.transport import tunnel
from app.core.tls import tls_failure_message


class WebSocketMixin(HandlerBase):
    """
    WebSocket tunnelling on the plain proxy path.
    """

    async def _handle_websocket(self, request: web.BaseRequest) -> web.WebSocketResponse:
        """
        Tunnel a WebSocket connection to the upstream server.

        Args:
            request: Upgrade request.

        Returns:
            WebSocket response used for the client side.
        """

        client_ws = web.WebSocketResponse()
        await client_ws.prepare(request)

        url = target_url(request)

        if url is None:
            await client_ws.close()

            return client_ws

        ws_url = url.replace('http://', 'ws://').replace('https://', 'wss://')
        headers = strip_hop_by_hop(request.headers)
        host = urlsplit(ws_url).hostname or ''

        try:
            upstream_ws = await self._session.ws_connect(url=ws_url, headers=headers, ssl=self._upstream_context(host))

        except Exception as error:
            logger.info('WebSocket upstream connect failed for %s: %s', ws_url, tls_failure_message(error, host) or error)
            await client_ws.close()

            return client_ws

        try:
            await tunnel(client_ws, upstream_ws)

        finally:
            for ws in (upstream_ws, client_ws):
                try:
                    await ws.close()

                except Exception:
                    pass

        return client_ws
