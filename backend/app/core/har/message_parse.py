"""
Validate the parts of one HAR message: method, URL, version, headers,
time stamps.

Every check raises `EntryError` with a short reason that never repeats
the rejected value, so a skipped entry can be reported safely.
"""

import re

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, List, Optional
from urllib.parse import urlsplit

from app.core.har.body import EntryError
from app.core.har.limits import MAX_HEADER_NAME, MAX_HEADER_VALUE, MAX_HEADERS, MAX_URL_LENGTH


TOKEN = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]{1,16}$")

LINE_BREAK = re.compile(r'[\r\n\x00]')

WEBSOCKET_SCHEMES = {'ws': 'http', 'wss': 'https'}


@dataclass(frozen=True)
class Target:
    """
    The parts of a request URL that a flow stores.

    Attributes:
        scheme: `http` or `https`.
        host: Lower-case host without brackets.
        port: Explicit or default port.
        path: Path, `/` when empty.
        query: Query without `?`, or None.
    """

    scheme: str
    host:   str
    port:   int
    path:   str
    query:  Optional[str]


def mapping(value: Any, label: str) -> dict:
    """
    Require a JSON object.

    Raises:
        EntryError: The value is not an object.
    """

    if not isinstance(value, dict):
        raise EntryError(f'{label} is missing or not an object')

    return value


def method(value: Any) -> str:
    """
    Require an HTTP method token.

    Raises:
        EntryError: The method is missing or not a token.
    """

    if not isinstance(value, str) or not TOKEN.match(value):
        raise EntryError('request.method is missing or not an HTTP method')

    return value


def target(value: Any) -> Target:
    """
    Require an absolute http(s) URL with a host.

    User information (`user:pass@`) and the fragment are not part of a
    request and are dropped. A `ws://` or `wss://` URL (browsers write
    WebSocket handshakes that way) is stored as `http` or `https`.

    Raises:
        EntryError: The URL is missing, too long, not http(s), has no
            host or an invalid port.
    """

    if not isinstance(value, str) or not value:
        raise EntryError('request.url is missing')

    if len(value) > MAX_URL_LENGTH or LINE_BREAK.search(value):
        raise EntryError('request.url is too long or contains a line break')

    parts = urlsplit(value)
    scheme = WEBSOCKET_SCHEMES.get(parts.scheme.lower(), parts.scheme.lower())

    if scheme not in ('http', 'https'):
        raise EntryError('request.url is not an http or https URL')

    try:
        host = (parts.hostname or '').lower()
        port = parts.port or (443 if scheme == 'https' else 80)

    except ValueError as error:
        raise EntryError('request.url has an invalid port') from error

    if not host or len(host) > 255:
        raise EntryError('request.url has no valid host')

    return Target(scheme, host, port, parts.path or '/', parts.query or None)


def version(value: Any) -> Optional[str]:
    """
    An HTTP version string, or None when missing.
    """

    if not isinstance(value, str) or not value:
        return None

    return value[:16]


def headers(value: Any, label: str) -> List[List[str]]:
    """
    Require a HAR header list and keep it in order.

    HTTP/2 and HTTP/3 pseudo-headers (`:authority`, `:path`, ...) are
    dropped: the stored message keeps the URL and method instead.

    Raises:
        EntryError: The list is missing or malformed, too long, or a
            name or value is too long or contains a line break.
    """

    if not isinstance(value, list):
        raise EntryError(f'{label} is missing or not an array')

    if len(value) > MAX_HEADERS:
        raise EntryError(f'{label} has more than {MAX_HEADERS} headers')

    pairs: List[List[str]] = []

    for item in value:
        name = item.get('name') if isinstance(item, dict) else None
        text = item.get('value') if isinstance(item, dict) else None

        if not isinstance(name, str) or not name or not isinstance(text, str):
            raise EntryError(f'{label} has a header without a name or value')

        if len(name) > MAX_HEADER_NAME or len(text) > MAX_HEADER_VALUE:
            raise EntryError(f'{label} has a header that is too long')

        if LINE_BREAK.search(name) or LINE_BREAK.search(text):
            raise EntryError(f'{label} has a header with a line break')

        if not name.startswith(':'):
            pairs.append([name, text])

    return pairs


def started(value: Any) -> datetime:
    """
    Require `startedDateTime` as an ISO 8601 time.

    Returns:
        Aware UTC datetime; a time without offset is read as UTC.

    Raises:
        EntryError: The value is missing or not ISO 8601.
    """

    if not isinstance(value, str):
        raise EntryError('startedDateTime is missing')

    try:
        moment = datetime.fromisoformat(value.strip().replace('Z', '+00:00'))

    except ValueError as error:
        raise EntryError('startedDateTime is not an ISO 8601 time') from error

    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)

    return moment.astimezone(timezone.utc)


def milliseconds(value: Any) -> Optional[int]:
    """
    A non-negative duration in milliseconds, or None.
    """

    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value < 0:
        return None

    return int(round(min(value, 2**31 - 1)))


def status(value: Any) -> Optional[int]:
    """
    Require a response status; 0 means no response.

    Raises:
        EntryError: The status is missing or out of range.
    """

    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 999:
        raise EntryError('response.status is missing or out of range')

    return value or None
