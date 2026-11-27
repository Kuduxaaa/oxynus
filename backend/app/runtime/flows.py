"""
Flow mapping and presentation helpers.

Converts captured exchanges into ProxyFlow rows and ProxyFlow rows into API
schemas. Shared by the proxy runtime (captured traffic) and the replay tool.
"""

import base64
import zlib

from typing import Any, Dict, List, Optional, Tuple

from app.core.proxy.capture import CapturedExchange
from app.core.scope import ScopePolicy
from app.models import FlowSource, ProxyFlow
from app.schemas.proxy import FlowDetail, FlowSummary, MessageBody


def flow_values(
    exchange: CapturedExchange,
    vault_id: int,
    policy:   ScopePolicy,
    source:   FlowSource = FlowSource.PROXY,
) -> Dict[str, Any]:
    """
    Map a captured exchange onto ProxyFlow columns.

    Args:
        exchange: Finished exchange.
        vault_id: Vault the flow belongs to.
        policy: Vault scope used to flag the flow.
        source: Proxy capture or replay.

    Returns:
        Column values.
    """

    return {
        'vault_id':           vault_id,
        'source':             source,
        'method':             exchange.method[:16],
        'scheme':             exchange.scheme,
        'host':               exchange.host[:255],
        'port':               exchange.port,
        'path':               exchange.path,
        'query':              exchange.query,
        'http_version':       exchange.http_version,
        'request_headers':    [list(pair) for pair in exchange.request_headers],
        'request_body':       exchange.request.getvalue() or None,
        'request_size':       exchange.request.size,
        'request_truncated':  exchange.request.truncated,
        'status_code':        exchange.status_code,
        'response_headers':   [list(pair) for pair in exchange.response_headers],
        'response_body':      exchange.response.getvalue() or None,
        'response_size':      exchange.response.size,
        'response_truncated': exchange.response.truncated,
        'mime_type':          exchange.mime_type,
        'duration_ms':        exchange.duration_ms,
        'in_scope':           policy.allows(exchange.host),
        'error':              exchange.error,
    }


def _header(headers: List[Tuple[str, str]], name: str) -> Optional[str]:
    """
    Find a header value by name.

    Args:
        headers: Header pairs.
        name: Lower-case header name.

    Returns:
        First matching value or None.
    """

    for key, value in headers:
        if key.lower() == name:
            return value

    return None


def _decode_content(data: bytes, encoding: Optional[str]) -> bytes:
    """
    Undo gzip/deflate content encoding for display when possible.

    Args:
        data: Stored body bytes.
        encoding: Content-Encoding header value.

    Returns:
        Decoded bytes, or the input unchanged if decoding is not possible.
    """

    if not encoding:
        return data

    token = encoding.lower().strip()

    try:
        if token in ('gzip', 'x-gzip'):
            return zlib.decompress(data, 16 + zlib.MAX_WBITS)

        if token == 'deflate':
            return zlib.decompress(data)

    except zlib.error:
        return data

    return data


def present_body(
    data:      Optional[bytes],
    size:      int,
    truncated: bool,
    headers:   List[Tuple[str, str]],
) -> Optional[MessageBody]:
    """
    Prepare a stored body for display.

    Args:
        data: Stored bytes.
        size: Original size on the wire.
        truncated: Whether storage truncated the body.
        headers: Message headers (for Content-Encoding).

    Returns:
        MessageBody as UTF-8 text when possible, base64 otherwise.
    """

    if not data:
        return None

    content = data if truncated else _decode_content(data, _header(headers, 'content-encoding'))

    try:
        return MessageBody(encoding='utf-8', content=content.decode('utf-8'), size=size, truncated=truncated)

    except UnicodeDecodeError:
        encoded = base64.b64encode(content).decode('ascii')

        return MessageBody(encoding='base64', content=encoded, size=size, truncated=truncated)


def summary(flow: ProxyFlow) -> FlowSummary:
    """
    Serialise a flow for history lists.

    Args:
        flow: ProxyFlow entity.

    Returns:
        FlowSummary.
    """

    return FlowSummary.model_validate(flow)


def detail(flow: ProxyFlow) -> FlowDetail:
    """
    Serialise a flow with headers and bodies.

    Args:
        flow: ProxyFlow entity.

    Returns:
        FlowDetail.
    """

    request_headers = [tuple(pair) for pair in flow.request_headers or []]
    response_headers = [tuple(pair) for pair in flow.response_headers or []]

    return FlowDetail(
        **summary(flow).model_dump(),
        url              = flow.url,
        http_version     = flow.http_version,
        request_headers  = request_headers,
        response_headers = response_headers,
        request_body     = present_body(flow.request_body, flow.request_size or 0, flow.request_truncated, request_headers),
        response_body    = present_body(flow.response_body, flow.response_size or 0, flow.response_truncated, response_headers),
    )
