"""
Proxy and HTTP history schemas.
"""

from typing import Annotated, List, Literal, Optional, Tuple

from pydantic import Field, StringConstraints

from app.models import FlowSource
from app.schemas.common import ReadSchema, Schema, UTCDateTime


Method = Annotated[str, StringConstraints(min_length=1, max_length=16, pattern=r'^[A-Za-z]+$')]

HeaderPair = Tuple[
    Annotated[str, StringConstraints(min_length=1, max_length=256)],
    Annotated[str, StringConstraints(max_length=8192)],
]


class FlowSummary(ReadSchema):
    """
    One row of HTTP history.
    """

    id:            int
    vault_id:      int
    source:        FlowSource
    method:        str
    scheme:        str
    host:          str
    port:          int
    path:          str
    query:         Optional[str] = None
    status_code:   Optional[int] = None
    response_size: int = 0
    mime_type:     Optional[str] = None
    duration_ms:   Optional[int] = None
    in_scope:      bool
    error:         Optional[str] = None
    created_at:    Optional[UTCDateTime] = None


class MessageBody(ReadSchema):
    """
    A request or response body prepared for display.

    Text bodies are returned as UTF-8; binary bodies as base64.
    """

    encoding:  Literal['utf-8', 'base64']
    content:   str
    size:      int
    truncated: bool


class FlowDetail(FlowSummary):
    """
    Full request/response exchange.
    """

    url:              str
    http_version:     Optional[str] = None
    request_headers:  List[Tuple[str, str]] = Field(default_factory=list)
    request_body:     Optional[MessageBody] = None
    response_headers: List[Tuple[str, str]] = Field(default_factory=list)
    response_body:    Optional[MessageBody] = None


class HostSummary(ReadSchema):
    """
    A host seen in history with its request count.
    """

    host:     str
    in_scope: bool
    count:    int


class ReplayRequest(Schema):
    """
    A request to send from the replay tool.
    """

    method:  Method
    url:     Annotated[str, StringConstraints(min_length=1, max_length=8192)]
    headers: List[HeaderPair] = Field(default_factory=list, max_length=200)
    body:    Optional[Annotated[str, StringConstraints(max_length=10_000_000)]] = None
    timeout: int = Field(default=30, ge=1, le=300)


class ProxyStatus(ReadSchema):
    """
    Runtime state of the intercepting proxy.
    """

    running:     bool
    host:        str
    port:        int
    vault_id:    Optional[int] = None
    ca_cert_url: str
    error:       Optional[str] = None


class ProxyControl(Schema):
    """
    Payload for starting the proxy or switching its capture vault.
    """

    vault_id: int
