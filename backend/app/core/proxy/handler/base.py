"""
State shared by the parts of the proxy handler.

`ProxyHandler` is assembled from mixins, one per concern (plain HTTP,
CONNECT, tunnel relay, intercept holds inside a tunnel, WebSocket, capture
hooks). They all read the attributes declared here.
"""

import asyncio
import logging
import ssl

from typing import Callable, Optional

from aiohttp import ClientSession

from app.core.proxy.capture import FlowSink
from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.intercept import Interceptor
from app.core.tls import DEFAULT_POLICY, UpstreamTLSPolicy


logger = logging.getLogger('ph-proxy.handler')

TLSPolicySource = Callable[[], UpstreamTLSPolicy]


class HandlerBase:
    """
    Configuration and collaborators of a proxy handler.

    Attributes:
        _settings: Listener, timeout and body limit configuration.
        _verbose: Log full headers.
        _certs: CA and per-host certificate manager.
        _sink: Receives finished exchanges, if set.
        _interceptor: Holds messages for review, if set.
        _tls: Returns the current upstream TLS policy.
        _session: Upstream HTTP session of the plain path.
        _stopping: Set when the proxy stops; ends open WebSocket relays.
    """

    def __init__(
        self,
        settings:    ProxySettings,
        verbose:     bool = False,
        certs:       Optional[CertManager] = None,
        sink:        Optional[FlowSink] = None,
        interceptor: Optional[Interceptor] = None,
        tls:         Optional[TLSPolicySource] = None,
    ) -> None:
        self._settings = settings
        self._verbose = verbose
        self._certs = certs or CertManager()
        self._sink = sink
        self._interceptor = interceptor
        self._tls: TLSPolicySource = tls or (lambda: DEFAULT_POLICY)
        self._session: Optional[ClientSession] = None
        self._stopping = asyncio.Event()

    def _upstream_context(self, host: str) -> ssl.SSLContext:
        """
        Client SSL context for an upstream host under the current policy.

        Args:
            host: Upstream host.

        Returns:
            Verifying context, or the insecure one for a host with an
            exception.
        """

        return self._tls().context(host)
