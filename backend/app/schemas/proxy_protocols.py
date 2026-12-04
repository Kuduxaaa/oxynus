"""
HTTP versions the proxy offers (`docs/guides/proxy/protocols.md`, "HTTP/2").
"""

from app.schemas.common import Schema


class ProxyProtocols(Schema):
    """
    Attributes:
        http2: Offer HTTP/2 inside CONNECT tunnels whose server speaks it.
    """

    http2: bool = True
