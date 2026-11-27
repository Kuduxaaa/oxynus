"""
Traffic capture primitives.

The proxy reports every finished exchange to an optional FlowSink. The sink
must not block: the proxy hands over a CapturedExchange and keeps relaying
traffic. Bodies are copied into size-capped buffers so capturing never holds
more than the configured limit per message in memory.
"""

import time

from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Protocol, Tuple


Headers = List[Tuple[str, str]]


class BodyBuffer:
    """
    Accumulates a message body up to a byte limit.

    Attributes:
        limit: Maximum number of bytes kept.
        size: Total number of bytes seen, including discarded ones.
        truncated: True once data beyond the limit was discarded.
    """

    def __init__(self, limit: int):
        self.limit = limit
        self.size = 0
        self.truncated = False
        self._chunks: List[bytes] = []
        self._kept = 0

    def feed(self, chunk: bytes) -> None:
        """
        Add a chunk of body data.

        Args:
            chunk: Raw bytes as relayed.
        """

        self.size += len(chunk)
        room = self.limit - self._kept

        if room <= 0:
            self.truncated = self.truncated or bool(chunk)

            return

        if len(chunk) > room:
            self.truncated = True
            chunk = chunk[:room]

        self._chunks.append(chunk)
        self._kept += len(chunk)

    def getvalue(self) -> bytes:
        """
        Kept body bytes.

        Returns:
            Concatenated body, at most `limit` bytes.
        """

        return b''.join(self._chunks)


@dataclass
class CapturedExchange:
    """
    One request/response exchange observed by the proxy.

    Attributes:
        method: HTTP method.
        scheme: http or https.
        host: Upstream host.
        port: Upstream port.
        path: Request path.
        query: Raw query string without '?'.
        http_version: Protocol version string.
        request_headers: Ordered request headers.
        request: Request body buffer.
        status_code: Response status, None if no response was received.
        response_headers: Ordered response headers.
        response: Response body buffer.
        error: Error description when the exchange failed.
        intercepted: A side of the exchange was held by the interceptor.
        edited: A held side was edited before it was sent.
        started: Monotonic start time.
        duration_ms: Total duration once finished.
    """

    method:           str
    scheme:           str
    host:             str
    port:             int
    path:             str
    query:            Optional[str]
    http_version:     Optional[str]
    request_headers:  Headers
    request:          BodyBuffer
    response:         BodyBuffer
    status_code:      Optional[int] = None
    response_headers: Headers = field(default_factory=list)
    error:            Optional[str] = None
    intercepted:      bool = False
    edited:           bool = False
    started:          float = field(default_factory=time.monotonic)
    duration_ms:      Optional[int] = None

    def finish(self, error: Optional[str] = None) -> 'CapturedExchange':
        """
        Mark the exchange as finished.

        Args:
            error: Failure description, if the exchange failed.

        Returns:
            The same exchange.
        """

        if error:
            self.error = error

        self.duration_ms = int((time.monotonic() - self.started) * 1000)

        return self

    @property
    def url(self) -> str:
        """
        Absolute request URL.

        Returns:
            URL including a non-default port and the query string.
        """

        default_port = 443 if self.scheme == 'https' else 80
        netloc = self.host if self.port == default_port else f'{self.host}:{self.port}'

        if ':' in self.host:
            netloc = f'[{self.host}]' if self.port == default_port else f'[{self.host}]:{self.port}'

        query = f'?{self.query}' if self.query else ''

        return f'{self.scheme}://{netloc}{self.path}{query}'

    @property
    def mime_type(self) -> Optional[str]:
        """
        Response media type without parameters.

        Returns:
            Media type such as 'text/html', or None.
        """

        for name, value in self.response_headers:
            if name.lower() == 'content-type':
                return value.split(';', 1)[0].strip().lower() or None

        return None


def header_pairs(items: Iterable[Tuple[str, str]]) -> Headers:
    """
    Copy headers into a plain list of pairs.

    Args:
        items: Header (name, value) pairs.

    Returns:
        List of (name, value) string tuples.
    """

    return [(str(name), str(value)) for name, value in items]


class FlowSink(Protocol):
    """
    Receiver of captured exchanges.
    """

    def submit(self, exchange: CapturedExchange) -> None:
        """
        Accept a finished exchange without blocking.

        Args:
            exchange: Captured exchange.
        """
