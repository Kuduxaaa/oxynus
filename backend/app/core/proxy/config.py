"""
Proxy configuration.
"""

from dataclasses import dataclass
from typing import Optional

from app.core.proxy.capture_budget import MemoryBudget

from app.core.proxy.constants import (
    CONNECT_TIMEOUT,
    DEFAULT_BODY_LIMIT,
    DEFAULT_PROXY_HOST,
    DEFAULT_PROXY_PORT,
    READ_TIMEOUT,
    TOTAL_TIMEOUT,
)


@dataclass
class ProxySettings:
    """
    Configuration for the ph-proxy forward proxy.

    Attributes:
        host: Interface to bind. Loopback by default; binding to all
            interfaces exposes the proxy to the local network.
        port: Listening port.
        connect_timeout: Upstream connect timeout in seconds.
        read_timeout: Upstream read timeout in seconds.
        total_timeout: Upstream total timeout in seconds.
        body_limit: Maximum captured bytes per request/response body;
            read for every new exchange, so it can change at runtime.
        budget: Memory budget shared by every captured body in flight;
            None leaves only the per-body limit.
        credential: Password other machines must give (`Proxy-Authorization:
            Basic phantom:<credential>`) while the user has chosen an
            exposed address; None when the listener is loopback or the
            deployment controls exposure.
        http2: Offer HTTP/2 inside CONNECT tunnels whose server speaks
            it; read for every new tunnel, so it can change at runtime.
    """

    host:            str                    = DEFAULT_PROXY_HOST
    port:            int                    = DEFAULT_PROXY_PORT
    connect_timeout: float                  = CONNECT_TIMEOUT
    read_timeout:    float                  = READ_TIMEOUT
    total_timeout:   float                  = TOTAL_TIMEOUT
    body_limit:      int                    = DEFAULT_BODY_LIMIT
    budget:          Optional[MemoryBudget] = None
    credential:      Optional[str]          = None
    http2:           bool                   = True
