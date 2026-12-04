"""
Proxy server lifecycle.

`ProxyServer` starts and stops the listener inside a running event loop, so
the API can embed it. `run()` is the blocking entry point of the standalone proxy (`make proxy`).
Stopping waits at most `SHUTDOWN_TIMEOUT` seconds for requests still in
flight (a slow upstream, an open tunnel) before cancelling them, so
stopping the proxy or the API never waits on a client.
"""

import asyncio
import logging

from functools import partial

from typing import Optional

from aiohttp import web

from app.core.proxy.capture import FlowSink
from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.constants import PLAIN_REQUEST_LIMIT
from app.core.proxy.handler import ProxyHandler
from app.core.proxy.handler.base import TLSPolicySource, UpstreamSource
from app.core.proxy.intercept import Interceptor
from app.core.tls import DEFAULT_POLICY, UpstreamTLSPolicy


logger = logging.getLogger('ph-proxy.server')

SHUTDOWN_TIMEOUT = 1.0


def make_request(server: web.Server, message, payload, protocol, writer, task) -> web.BaseRequest:
    """
    A request that may carry a body up to PLAIN_REQUEST_LIMIT; aiohttp's
    own default (1 MiB) would refuse ordinary uploads with a 413.
    """

    return web.BaseRequest(message, payload, protocol, writer, task, server._loop, client_max_size=PLAIN_REQUEST_LIMIT)


class ProxyServer:
    """
    Embeddable intercepting proxy.

    Attributes:
        settings: Listener and timeout configuration.
        certs: CA and per-host certificate manager.

    `tls` returns the upstream TLS policy and `upstream` the upstream proxy
    (or None) for each new connection, so the embedding application can
    change them while the listener runs.
    """

    def __init__(
        self,
        settings:    ProxySettings,
        certs:       Optional[CertManager] = None,
        sink:        Optional[FlowSink] = None,
        verbose:     bool = False,
        interceptor: Optional[Interceptor] = None,
        tls:         Optional[TLSPolicySource] = None,
        upstream:    Optional[UpstreamSource] = None,
    ):
        self.settings = settings
        self.certs = certs or CertManager()

        self._handler = ProxyHandler(
            settings,
            verbose     = verbose,
            certs       = self.certs,
            sink        = sink,
            interceptor = interceptor,
            tls         = tls,
            upstream    = upstream,
        )
        self._runner: Optional[web.ServerRunner] = None

    @property
    def running(self) -> bool:
        """
        Whether the listener is active.

        Returns:
            True after a successful start and before stop.
        """

        return self._runner is not None

    async def start(self) -> None:
        """
        Bind the listener.

        Raises:
            OSError: If the address is already in use or not permitted.
        """

        if self._runner is not None:
            return

        await self._handler.start()

        server = web.Server(self._handler.handle)
        server.request_factory = partial(make_request, server)
        runner = web.ServerRunner(server, handle_signals=False, shutdown_timeout=SHUTDOWN_TIMEOUT)
        await runner.setup()

        try:
            await web.TCPSite(runner, self.settings.host, self.settings.port).start()

        except Exception:
            await runner.cleanup()
            await self._handler.stop()

            raise

        self._runner = runner

        logger.info('ph-proxy listening on %s:%d', self.settings.host, self.settings.port)

    async def stop(self) -> None:
        """
        Close the listener and the upstream session.
        """

        if self._runner is None:
            return

        self._handler.end_websockets()

        await self._runner.cleanup()
        await self._handler.stop()

        self._runner = None

        logger.info('ph-proxy stopped')


async def _serve(settings: ProxySettings, verbose: bool, tls: UpstreamTLSPolicy) -> None:
    """
    Run a standalone proxy until cancelled.

    Args:
        settings: Proxy configuration.
        verbose: Log full headers.
        tls: Upstream TLS policy.
    """

    server = ProxyServer(settings, verbose=verbose, tls=lambda: tls)
    await server.start()

    logger.info('CA certificate: %s', server.certs.ca_cert_path)
    logger.info('Install the CA in your browser/system to inspect HTTPS traffic')

    if tls.allow_insecure:
        logger.warning('Upstream TLS certificates are NOT verified (--insecure)')

    elif tls.insecure_hosts:
        logger.warning('Upstream TLS is not verified for: %s', ', '.join(tls.insecure_hosts))

    try:
        await asyncio.Event().wait()

    finally:
        await server.stop()


def run(
    port:    int = 8080,
    verbose: bool = False,
    host:    str = '127.0.0.1',
    tls:     UpstreamTLSPolicy = DEFAULT_POLICY,
    **kwargs,
) -> None:
    """
    Start ph-proxy as a blocking standalone process (`make proxy`).

    Args:
        port: Listening port.
        verbose: Log full request and response headers.
        host: Interface to bind; loopback by default.
        tls: Upstream TLS policy; verifies every host by default.
        **kwargs: Extra ProxySettings fields.
    """

    logging.basicConfig(
        level  = logging.INFO,
        format = '%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    )

    settings = ProxySettings(host=host, port=port, **kwargs)

    try:
        asyncio.run(_serve(settings, verbose, tls))

    except KeyboardInterrupt:
        logger.info('ph-proxy shutdown complete')
