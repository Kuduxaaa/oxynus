"""
httpx transport that sends requests through the upstream proxy.

Replay, Repeater, Intruder and scans build their httpx clients with
`transport=upstream_transport(...)`: each request goes through the
upstream proxy, or directly when its host is loopback or matches a bypass
pattern (`UpstreamProxy.applies`). SOCKS5 needs the `socksio` package,
which httpx uses for `socks5://` proxies.
"""

import ssl

from typing import Optional

import httpx

from app.core.upstream_proxy import UpstreamProxy


class RoutingTransport(httpx.AsyncBaseTransport):
    """
    Direct or proxied, chosen per request host.
    """

    def __init__(self, proxy: UpstreamProxy, direct: httpx.AsyncBaseTransport, proxied: httpx.AsyncBaseTransport):
        self._proxy = proxy
        self._direct = direct
        self._proxied = proxied

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        transport = self._proxied if self._proxy.applies(request.url.host) else self._direct

        return await transport.handle_async_request(request)

    async def aclose(self) -> None:
        await self._direct.aclose()
        await self._proxied.aclose()


def upstream_transport(
    proxy:  Optional[UpstreamProxy],
    verify: ssl.SSLContext,
    limits: Optional[httpx.Limits] = None,
) -> Optional[httpx.AsyncBaseTransport]:
    """
    The transport for a client, or None to let httpx connect directly.

    Args:
        proxy: The upstream proxy, if one is set.
        verify: TLS context for the sites (the proxy itself is reached with
            the default context for `https://` proxies).
        limits: Connection limits of the client.
    """

    if proxy is None:
        return None

    options = {'verify': verify, **({'limits': limits} if limits else {})}

    return RoutingTransport(
        proxy,
        httpx.AsyncHTTPTransport(**options),
        httpx.AsyncHTTPTransport(proxy=httpx.Proxy(proxy.url()), **options),
    )
