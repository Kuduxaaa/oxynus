"""
Result rows of an attack.

A row is built once per request, sent or refused, and handed to the
writer. Matchers run on the response here, with the stored body's
content codings removed (bounded), so a gzip response matches the text
it contains.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

from app.core.intruder import MatchSample, Matcher, OutgoingRequest, evaluate
from app.core.proxy.capture import BodyBuffer
from app.core.proxy.content import decode_content
from app.runtime.intruder.payloads import Resolved
from app.runtime.intruder.sender import Exchange


@dataclass(frozen=True)
class Attempted:
    """
    What a request was, or would have been.

    Attributes:
        method: Request method.
        url: Absolute URL.
        request: The request, when it could be built.
    """

    method:  str
    url:     str
    request: Optional[OutgoingRequest] = None


def header(headers: Sequence[Any], name: str) -> Optional[str]:
    """
    First value of a header.
    """

    return next((value for key, value in headers if key.lower() == name), None)


def result_row(
    attack_id: int,
    index:     int,
    resolved:  Resolved,
    attempted: Attempted,
    exchange:  Optional[Exchange],
    error:     Optional[str],
    matchers:  Sequence[Matcher],
    limit:     int,
) -> Dict[str, Any]:
    """
    The stored row of one request.

    Args:
        attack_id: Attack primary key.
        index: Request index.
        resolved: Its payloads.
        attempted: The request.
        exchange: What sending it produced, None when refused.
        error: Why it was refused.
        matchers: Compiled matchers.
        limit: Capture body limit.

    Returns:
        Column values of an `attack_results` row.
    """

    request = attempted.request
    body = request.body if request is not None else b''
    response: Optional[BodyBuffer] = exchange.body if exchange is not None else None
    response_headers = list(exchange.headers) if exchange is not None else []
    response_body = response.getvalue() if response is not None else b''
    status = exchange.status_code if exchange is not None else None
    duration = exchange.duration_ms if exchange is not None else 0
    matched: List[str] = []

    if status is not None:
        sample = MatchSample(
            status_code = status,
            length      = response.size if response is not None else 0,
            duration_ms = duration,
            headers     = response_headers,
            body        = decode_content(response_body, header(response_headers, 'content-encoding')).data,
        )

        matched = evaluate(matchers, sample)

    content_type = header(response_headers, 'content-type')

    return {
        'attack_id':          attack_id,
        'idx':                index,
        'payloads':           resolved.records,
        'payload_text':       '\n'.join(record['value'] for record in resolved.records),
        'method':             attempted.method[:16],
        'url':                attempted.url,
        'request_headers':    [list(pair) for pair in request.headers] if request is not None else [],
        'request_body':       body[:limit] or None,
        'request_size':       len(body),
        'request_truncated':  len(body) > limit,
        'status_code':        status or 0,
        'response_headers':   [list(pair) for pair in response_headers],
        'response_body':      response_body or None,
        'response_size':      response.size if response is not None else 0,
        'response_truncated': response.truncated if response is not None else False,
        'mime_type':          content_type.split(';', 1)[0].strip().lower()[:255] or None if content_type else None,
        'duration_ms':        duration,
        'matched':            matched,
        'is_match':           bool(matched),
        'error':              error if error is not None else (exchange.error if exchange is not None else None),
        'sent':               exchange is not None and exchange.sent,
        'attempts':           exchange.attempts if exchange is not None else 0,
        'observed_at':        datetime.now(timezone.utc),
    }
