"""
Upstream proxy settings: what clients send and read.
"""

from typing import Annotated, List, Optional

from pydantic import Field, StringConstraints

from app.core.upstream_proxy import MAX_BYPASS
from app.schemas.common import ReadSchema, Schema


BypassPattern = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=253)]


class UpstreamProxyUpdate(Schema):
    """
    Full replacement of the upstream proxy settings.

    Attributes:
        enabled: Send research traffic through the proxy.
        url: `http://`, `https://` or `socks5://` host:port, without
            credentials.
        username: User name, if the proxy asks for one.
        password: New password; None keeps the saved one, "" removes it.
        bypass: Host patterns sent directly (`*.internal`, `10.*`).
    """

    enabled:  bool = False
    url:      Annotated[str, StringConstraints(strip_whitespace=True, max_length=512)] = ''
    username: Optional[Annotated[str, StringConstraints(max_length=256)]] = None
    password: Optional[Annotated[str, StringConstraints(max_length=512)]] = None
    bypass:   List[BypassPattern] = Field(default_factory=list, max_length=MAX_BYPASS)


class UpstreamProxySettings(ReadSchema):
    """
    Upstream proxy settings in effect; the password is never returned.
    """

    enabled:      bool
    url:          str
    username:     Optional[str] = None
    has_password: bool = False
    bypass:       List[str]
    socks:        bool = False


class UpstreamProxyTestResult(ReadSchema):
    """
    Result of opening a connection through the proxy.

    Attributes:
        ok: The proxy opened a tunnel to the test host.
        message: What happened, in words.
        elapsed_ms: Time to open the tunnel.
    """

    ok:         bool
    message:    str
    elapsed_ms: int
