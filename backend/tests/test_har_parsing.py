"""
HAR core tests: document checks, entry validation with reasons, body
text in both directions, and the fields an entry is built with.
"""

import base64
import json

from datetime import datetime, timezone

import pytest

from app.core.exceptions import InvalidValueError
from app.core.har import EntryError, HarBody, HarExchange, build_entry, entry_text, head, load_document, parse_entry, tail
from app.core.har import document_parse
from app.core.har.body import read_text, text_fields
from app.core.har.fields import request_cookies, response_cookies
from tests.har_support import entry, har


LIMIT = 1024


def test_document_must_be_har_json() -> None:
    """
    Bad JSON, NaN, and JSON without `log.entries` are refused as a whole.
    """

    for content in (b'{not json', b'{"log": {"entries": [NaN]}}', b'[]', b'{"log": {}}', b'{"log": {"entries": {}}}'):
        with pytest.raises(InvalidValueError):
            load_document(content)

    document = load_document(json.dumps(har(entry())).encode('utf-16'))

    assert len(document.entries) == 1 and document.creator == {'name': 'pytest', 'version': '1'}


def test_document_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Files over the byte limit or the entry limit are refused with the
    limit in the details.
    """

    monkeypatch.setattr(document_parse, 'MAX_IMPORT_ENTRIES', 2)

    with pytest.raises(InvalidValueError) as error:
        load_document(json.dumps(har(entry(), entry(), entry())).encode())

    assert error.value.details == {'limit': 2, 'entries': 3}

    monkeypatch.setattr(document_parse, 'MAX_HAR_BYTES', 10)

    with pytest.raises(InvalidValueError) as error:
        load_document(json.dumps(har()).encode())

    assert error.value.details['limit'] == 10


@pytest.mark.parametrize(('change', 'reason'), [
    (lambda item: item.pop('startedDateTime'), 'startedDateTime is missing'),
    (lambda item: item.update(startedDateTime='yesterday'), 'startedDateTime is not an ISO 8601 time'),
    (lambda item: item.pop('request'), 'request is missing or not an object'),
    (lambda item: item['request'].update(method='GET /x'), 'request.method is missing or not an HTTP method'),
    (lambda item: item['request'].update(url='ftp://a.test/'), 'request.url is not an http or https URL'),
    (lambda item: item['request'].update(url='https:///path'), 'request.url has no valid host'),
    (lambda item: item['request'].update(url='https://a.test:99999/'), 'request.url has an invalid port'),
    (lambda item: item['request'].pop('headers'), 'request.headers is missing or not an array'),
    (lambda item: item['request']['headers'].append({'name': 'X'}), 'request.headers has a header without a name or value'),
    (lambda item: item['request']['headers'].append({'name': 'X', 'value': 'a\r\nInjected: 1'}), 'request.headers has a header with a line break'),
    (lambda item: item['response'].update(status=1000), 'response.status is missing or out of range'),
    (lambda item: item['response']['content'].update(text='%%%', encoding='base64'), 'response body is not valid base64'),
    (lambda item: item['response']['content'].update(encoding='gzip'), 'response body encoding is not supported'),
])
def test_invalid_entries_have_a_reason(change, reason: str) -> None:
    """
    Each broken field is reported with a fixed reason that never repeats
    the rejected value.
    """

    item = entry()
    change(item)

    with pytest.raises(EntryError) as error:
        parse_entry(item, LIMIT)

    assert str(error.value) == reason


def test_entry_values() -> None:
    """
    URL parts, header order and duplicates, times and bodies are kept;
    HTTP/2 pseudo-headers and URL fragments are dropped.
    """

    item = entry(
        url      = 'https://user:pw@App.Test:8443/a/b?x=1&x=2#frag',
        method   = 'POST',
        started  = '2026-11-20T10:00:00.250+01:00',
        request  = {
            'headers':  [
                {'name': ':authority', 'value': 'app.test'},
                {'name': 'Cookie', 'value': 'a=1'},
                {'name': 'Cookie', 'value': 'b=2'},
            ],
            'postData': {'mimeType': 'application/octet-stream', 'text': base64.b64encode(b'\x00\xff').decode(), 'encoding': 'base64'},
            'bodySize': 2,
        },
    )

    parsed = parse_entry(item, LIMIT)

    assert (parsed.target.scheme, parsed.target.host, parsed.target.port) == ('https', 'app.test', 8443)
    assert (parsed.target.path, parsed.target.query) == ('/a/b', 'x=1&x=2')
    assert parsed.url == 'https://app.test:8443/a/b?x=1&x=2'
    assert parsed.request_headers == [['Cookie', 'a=1'], ['Cookie', 'b=2']]
    assert parsed.request.data == b'\x00\xff' and parsed.response.data == b'hello'
    assert parsed.started_at == datetime(2026, 11, 20, 9, 0, 0, 250000, tzinfo=timezone.utc)
    assert parsed.duration_ms == 42 and parsed.mime_type == 'text/plain'


def test_bodies_are_truncated_at_the_body_limit() -> None:
    """
    Bodies over the limit keep their start, their size and the flag, like
    captured traffic; a body marked truncated by a Phantom export stays
    marked.
    """

    big = 'x' * (LIMIT + 10)
    parsed = parse_entry(entry(response={'content': {'size': len(big), 'mimeType': 'text/plain', 'text': big}, 'bodySize': -1}), LIMIT)

    assert len(parsed.response.data) == LIMIT and parsed.response.size == LIMIT + 10 and parsed.response.truncated

    marked = parse_entry(entry(_phantom={'truncated': {'request': False, 'response': True}}), LIMIT)

    assert marked.response.truncated and not marked.request.truncated


def test_no_response_keeps_the_error() -> None:
    """
    Status 0 means no response; the error comes from `_error` or a
    generic reason.
    """

    failed = parse_entry(entry(status=0, _error='net::ERR_CONNECTION_REFUSED'), LIMIT)

    assert failed.status_code is None and failed.error == 'net::ERR_CONNECTION_REFUSED'
    assert parse_entry(entry(status=0), LIMIT).error == 'No response was recorded in the HAR file'


def test_form_params_without_text_become_the_body() -> None:
    """
    A producer that wrote only `postData.params` gets them encoded as a
    form body.
    """

    item = entry(method='POST', request={'postData': {'mimeType': 'application/x-www-form-urlencoded', 'params': [
        {'name': 'user', 'value': 'alice'}, {'name': 'q', 'value': 'a b'},
    ]}})

    assert parse_entry(item, LIMIT).request.data == b'user=alice&q=a+b'


def test_body_text_round_trip() -> None:
    """
    UTF-8 text in a textual type is written as text; binary or non-UTF-8
    bytes as base64; reading reverses both exactly.
    """

    assert text_fields('héllo'.encode(), 'text/html') == {'text': 'héllo'}
    assert text_fields(b'{"a":1}', None) == {'text': '{"a":1}'}

    for data, mime in ((b'\x89PNG\r\n\x1a\n\x00', 'image/png'), (b'caf\xe9', 'text/plain')):
        fields = text_fields(data, mime)

        assert fields['encoding'] == 'base64'
        assert read_text(fields['text'], fields['encoding'], 'response') == data

    assert read_text('aGk=\n', 'base64', 'response') == b'hi'


def test_cookies_are_derived_from_headers() -> None:
    """
    Request cookies come from Cookie headers, response cookies with their
    attributes from Set-Cookie.
    """

    assert request_cookies([('Cookie', 'a=1; b=two'), ('Accept', '*/*')]) == [{'name': 'a', 'value': '1'}, {'name': 'b', 'value': 'two'}]
    assert response_cookies([('Set-Cookie', 'sid=abc; Path=/; HttpOnly; Secure; SameSite=Lax')]) == [
        {'name': 'sid', 'value': 'abc', 'path': '/', 'httpOnly': True, 'secure': True, 'sameSite': 'Lax'},
    ]


def test_built_entry_and_streamed_document() -> None:
    """
    An entry carries the HAR 1.2 fields, the reason phrase, timings and a
    comment for a truncated body; head + entries + tail is valid JSON.
    """

    exchange = HarExchange(
        url              = 'https://a.test/p?x=1',
        query            = 'x=1',
        method           = 'POST',
        http_version     = 'HTTP/1.1',
        request_headers  = [('Content-Type', 'application/x-www-form-urlencoded')],
        request_body     = HarBody(b'a=1&b=2', 'application/x-www-form-urlencoded', 7),
        status_code      = 302,
        response_headers = [('Location', '/next'), ('Content-Type', 'text/html')],
        response_body    = HarBody(b'<p>', 'text/html', 9000, truncated=True),
        finished_at      = datetime(2026, 11, 20, 10, 0, 1, tzinfo=timezone.utc),
        duration_ms      = 1000,
        phantom          = {'flow_id': 7},
    )

    built = build_entry(exchange)

    assert built['startedDateTime'] == '2026-11-20T10:00:00.000Z' and built['time'] == 1000
    assert built['request']['queryString'] == [{'name': 'x', 'value': '1'}]
    assert built['request']['postData']['params'] == [{'name': 'a', 'value': '1'}, {'name': 'b', 'value': '2'}]
    assert built['response']['statusText'] == 'Found' and built['response']['redirectURL'] == '/next'
    assert built['response']['bodySize'] == 9000 and built['response']['content']['size'] == 3
    assert 'truncated' in built['comment'] and 'truncated' in built['response']['content']['comment']
    assert built['timings'] == {'send': 0, 'wait': 1000, 'receive': 0} and built['_phantom'] == {'flow_id': 7}

    text = head('9.9', {'redacted': True}) + entry_text(built, True) + entry_text(built, False) + tail()
    parsed = json.loads(text)

    assert parsed['log']['creator'] == {'name': 'Phantom', 'version': '9.9'}
    assert len(parsed['log']['entries']) == 2 and parsed['log']['entries'][1]['request']['method'] == 'POST'
