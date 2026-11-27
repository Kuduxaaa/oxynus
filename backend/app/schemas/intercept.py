"""
Intercept schemas.
"""

from typing import Annotated, List, Literal, Optional, Tuple

from pydantic import Field, StringConstraints

from app.schemas.common import ReadSchema, Schema, UTCDateTime
from app.schemas.proxy import MessageBody, Method


Direction = Literal['request', 'response']

BodyEncoding = Literal['utf-8', 'base64']

DecisionName = Literal['forward', 'drop']

ReleaseReasonName = Literal['user', 'release', 'disabled', 'timeout', 'stopped', 'cancelled']

HeaderName = Annotated[str, StringConstraints(
    min_length = 1,
    max_length = 256,
    pattern    = r"^[!#$%&'*+.^_`|~0-9A-Za-z-]+$",
)]

HeaderValue = Annotated[str, StringConstraints(
    max_length = 8192,
    pattern    = r'^[^\r\n\x00]*$',
)]

EditedBody = Annotated[str, StringConstraints(
    max_length       = 10_000_000,
    strip_whitespace = False,
)]


class InterceptUpdate(Schema):
    """
    Change the intercept switch or options; omitted fields keep their value.

    Attributes:
        enabled: Hold matching traffic. Turning it off forwards everything
            that is held, unchanged.
        requests: Hold requests before they are sent upstream.
        responses: Hold responses before they are returned to the client.
        in_scope_only: Hold only traffic to hosts in the capture vault's
            scope.
    """

    enabled:       Optional[bool] = None
    requests:      Optional[bool] = None
    responses:     Optional[bool] = None
    in_scope_only: Optional[bool] = None


class InterceptItemSummary(ReadSchema):
    """
    A message waiting for a decision.

    `method` and `url` always describe the request; for a response item it
    is the request as it was sent.

    Attributes:
        id: Item identifier, unique while the application runs.
        direction: 'request' or 'response'.
        vault_id: Capture vault.
        method: Request method.
        url: Request URL.
        scheme: http or https.
        host: Upstream host.
        port: Upstream port.
        in_scope: Whether the host is in the vault scope.
        status_code: Response status, for response items.
        body_size: Size of the held body (declared size when it is larger
            than the body limit).
        body_editable: False when the body exceeds the body limit; only
            the start line and headers can be edited then.
        created_at: When the message was held.
        expires_at: When it is forwarded unchanged without a decision.
    """

    id:            int
    direction:     Direction
    vault_id:      Optional[int] = None
    method:        str
    url:           str
    scheme:        str
    host:          str
    port:          int
    in_scope:      bool
    status_code:   Optional[int] = None
    body_size:     int
    body_editable: bool
    created_at:    UTCDateTime
    expires_at:    UTCDateTime


class RawBody(ReadSchema):
    """
    The held body bytes as they will be sent, for editing.

    Unlike MessageBody, content codings are not removed: an edit replaces
    these bytes exactly.

    Attributes:
        encoding: UTF-8 text when the bytes decode, otherwise base64.
        content: The bytes in that encoding.
        size: Number of bytes.
    """

    encoding: BodyEncoding
    content:  str
    size:     int


class InterceptItemDetail(InterceptItemSummary):
    """
    A held message with its headers and body.

    Attributes:
        http_version: Protocol version of the held message.
        reason: Reason phrase, for response items.
        headers: Headers of the held message, in order.
        body: Body prepared for display, like flow bodies.
        raw_body: Editable body bytes; None when the body is empty or not
            editable.
        request_headers: For response items, the headers of the request
            that was sent.
        request_body: For response items, the body of that request.
    """

    http_version:    Optional[str] = None
    reason:          Optional[str] = None
    headers:         List[Tuple[str, str]] = Field(default_factory=list)
    body:            Optional[MessageBody] = None
    raw_body:        Optional[RawBody] = None
    request_headers: List[Tuple[str, str]] = Field(default_factory=list)
    request_body:    Optional[MessageBody] = None


class InterceptState(ReadSchema):
    """
    Intercept switch, options and held messages.

    Attributes:
        enabled: The switch is on.
        requests: Requests are held.
        responses: Responses are held.
        in_scope_only: Only in-scope hosts are held.
        timeout: Seconds after which a held message is forwarded unchanged.
        held: Messages waiting for a decision, oldest first.
    """

    enabled:       bool
    requests:      bool
    responses:     bool
    in_scope_only: bool
    timeout:       float
    held:          List[InterceptItemSummary] = Field(default_factory=list)


class InterceptEdit(Schema):
    """
    Changes applied to a held message before it is forwarded.

    Omitted fields keep the held value. `method` and `url` apply to
    requests, `status_code` and `reason` to responses. `headers` replaces
    the whole header list; Content-Length and Transfer-Encoding are always
    recomputed by the proxy. Inside an HTTPS tunnel the URL may only change
    its path and query.

    Attributes:
        method: New request method.
        url: New absolute request URL.
        status_code: New response status.
        reason: New reason phrase.
        headers: New ordered header list.
        body: New body, in `body_encoding`.
        body_encoding: 'utf-8' text or 'base64' bytes.
    """

    method:        Optional[Method] = None
    url:           Optional[Annotated[str, StringConstraints(min_length=1, max_length=8192, pattern=r'^\S+$')]] = None
    status_code:   Optional[int] = Field(default=None, ge=200, le=599)
    reason:        Optional[Annotated[str, StringConstraints(max_length=128, pattern=r'^[^\r\n\x00]*$')]] = None
    headers:       Optional[List[Tuple[HeaderName, HeaderValue]]] = Field(default=None, max_length=500)
    body:          Optional[EditedBody] = None
    body_encoding: BodyEncoding = 'utf-8'


class InterceptReleased(ReadSchema):
    """
    How a held message was released.

    Attributes:
        id: Item identifier.
        direction: 'request' or 'response'.
        vault_id: Capture vault.
        decision: 'forward' or 'drop'.
        reason: 'user', 'release' (forward all), 'disabled', 'timeout',
            'stopped' (proxy stopped) or 'cancelled' (client went away).
        edited: An edited message was sent.
    """

    id:        int
    direction: Direction
    vault_id:  Optional[int] = None
    decision:  DecisionName
    reason:    ReleaseReasonName
    edited:    bool


class InterceptReleaseResult(ReadSchema):
    """
    Result of forwarding everything that is held.

    Attributes:
        released: Number of released messages.
    """

    released: int
