"""
Request tracing with W3C Trace Context (`docs/reference/diagnostics.md`,
Tracing).

Every HTTP request to the API gets a trace: an incoming `traceparent`
from a reverse proxy or client is continued (same trace ID, a new span),
otherwise a new trace starts. The response carries the `traceparent` of
Phantom's span and a `Server-Timing` header with the time spent, and
every log line written while the request runs names its trace ID, so a
slow or failed request can be followed from the proxy's log into
Phantom's. Requests slower than `TRACE_SLOW_MS` are logged with their
method, route and duration. Requests Phantom makes to targets (scanner,
Repeater, Intruder) never get a trace header: test traffic stays exactly
as the user wrote it.
"""

import logging
import re
import secrets
import time

from contextvars import ContextVar
from typing import Any, Awaitable, Callable, Dict, Optional, Tuple


TRACEPARENT = re.compile(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$')
ZERO_TRACE = '0' * 32
ZERO_SPAN = '0' * 16

current_trace: ContextVar[Optional[str]] = ContextVar('current_trace', default=None)


def parse(header: Optional[str]) -> Optional[Tuple[str, str, str]]:
    """
    Trace ID, parent span and flags of a valid `traceparent`, else None.
    """

    match = TRACEPARENT.match((header or '').strip().lower())

    if match is None or match.group(1) == ZERO_TRACE or match.group(2) == ZERO_SPAN:
        return None

    return match.group(1), match.group(2), match.group(3)


def start(header: Optional[str]) -> Tuple[str, str, str]:
    """
    The trace to run a request in: the caller's continued, or a new one.

    Returns:
        Trace ID, this span's ID, and flags.
    """

    parent = parse(header)
    span = secrets.token_hex(8)

    if parent is None:
        return secrets.token_hex(16), span, '01'

    return parent[0], span, parent[2]


class TraceFilter(logging.Filter):
    """
    Adds `trace_id` to log records ('-' outside a request).
    """

    def filter(self, record: logging.LogRecord) -> bool:
        record.trace_id = current_trace.get() or '-'

        return True


class TraceMiddleware:
    """
    Pure ASGI middleware: trace context in, `traceparent` and
    `Server-Timing` out, slow requests logged.
    """

    def __init__(self, app: Callable[..., Awaitable[None]], slow_ms: int = 1000, log: Optional[logging.Logger] = None):
        self.app = app
        self.slow_ms = slow_ms
        self.log = log or logging.getLogger('app')

    async def __call__(self, scope: Dict[str, Any], receive: Callable, send: Callable) -> None:
        if scope.get('type') != 'http':
            await self.app(scope, receive, send)

            return

        headers = {key.decode('latin-1').lower(): value.decode('latin-1') for key, value in scope.get('headers') or ()}
        trace_id, span_id, flags = start(headers.get('traceparent'))
        began = time.perf_counter()
        token = current_trace.set(trace_id)
        status = {'code': 0}

        async def traced_send(message: Dict[str, Any]) -> None:
            if message.get('type') == 'http.response.start':
                status['code'] = message.get('status', 0)
                elapsed = (time.perf_counter() - began) * 1000
                extra = [
                    (b'traceparent', f'00-{trace_id}-{span_id}-{flags}'.encode('ascii')),
                    (b'server-timing', f'app;dur={elapsed:.1f}'.encode('ascii')),
                ]
                message = {**message, 'headers': [*message.get('headers', []), *extra]}

            await send(message)

        try:
            await self.app(scope, receive, traced_send)

        finally:
            elapsed = (time.perf_counter() - began) * 1000

            if elapsed >= self.slow_ms:
                self.log.warning('Slow request: %s %s answered %s in %.0f ms', scope.get('method'), scope.get('path'), status['code'] or '-', elapsed)

            current_trace.reset(token)
