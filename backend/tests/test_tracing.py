"""
Request tracing: an incoming W3C traceparent is continued with a new
span, a request without one starts a trace, the response carries
Server-Timing, slow requests are logged, and log lines name the trace.
"""

import logging

from fastapi.testclient import TestClient

from app.core.tracing import TraceFilter, TraceMiddleware, current_trace, parse, start


CALLER = '00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01'


def test_a_callers_trace_is_continued_with_a_new_span(client: TestClient) -> None:
    response = client.get('/api/v1/system/health', headers={'traceparent': CALLER})
    trace_id, span_id, flags = parse(response.headers['traceparent'])

    assert trace_id == '4bf92f3577b34da6a3ce929d0e0e4736' and flags == '01'
    assert span_id != '00f067aa0ba902b7'
    assert response.headers['server-timing'].startswith('app;dur=')


def test_a_request_without_a_trace_starts_one(client: TestClient) -> None:
    first = parse(client.get('/api/v1/system/health').headers['traceparent'])
    second = parse(client.get('/api/v1/system/health', headers={'traceparent': 'garbage'}).headers['traceparent'])

    assert first and second and first[0] != second[0]


def test_invalid_and_all_zero_parents_are_ignored() -> None:
    assert parse('00-' + '0' * 32 + '-00f067aa0ba902b7-01') is None
    assert parse('00-4bf92f3577b34da6a3ce929d0e0e4736-' + '0' * 16 + '-01') is None
    assert parse('ff-short') is None
    assert start(None)[0] != start(None)[0]


class Recorder(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def test_slow_requests_are_logged_with_their_trace() -> None:
    log = logging.getLogger('tracing-test')
    recorder = Recorder()
    recorder.addFilter(TraceFilter())
    log.addHandler(recorder)
    log.setLevel(logging.INFO)
    log.propagate = False
    seen = {}

    async def app(scope, receive, send) -> None:
        seen['trace'] = current_trace.get()
        log.info('inside')
        await send({'type': 'http.response.start', 'status': 204, 'headers': []})
        await send({'type': 'http.response.body', 'body': b''})

    sent = []

    async def send(message) -> None:
        sent.append(message)

    async def receive() -> dict:
        return {'type': 'http.request'}

    import asyncio

    asyncio.run(TraceMiddleware(app, slow_ms=0, log=log)({'type': 'http', 'method': 'GET', 'path': '/x', 'headers': [(b'traceparent', CALLER.encode())]}, receive, send))

    assert seen['trace'] == '4bf92f3577b34da6a3ce929d0e0e4736'
    assert recorder.records[0].trace_id == seen['trace']
    assert 'Slow request: GET /x answered 204' in recorder.records[-1].getMessage()
    assert current_trace.get() is None

    log.removeHandler(recorder)
