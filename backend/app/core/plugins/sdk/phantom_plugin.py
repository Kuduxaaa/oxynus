"""
The Phantom plugin SDK, version 1 (`docs/plugins/index.md`).

Plugins import this module inside their own process; it has no
dependencies and never talks to Phantom. It describes the data each kind
of handler receives and returns, and has helpers that build the HAR
entries an importer returns.

    import phantom_plugin as sdk

    def export_csv(request: sdk.ReportRequest) -> sdk.ReportResult:
        ...

A handler is a plain function: it gets one dict and returns one dict.
Everything is JSON: text stays text, bytes travel as base64.
"""

import base64

from typing import Any, Dict, List, Optional, Sequence, Tuple, TypedDict


SDK_VERSION = 1


class ReportRequest(TypedDict):
    """
    Input of a report format handler.

    report: The report document: title, template, status, branding,
        meta, sections (with finding, evidence, files), labels, scope,
        generated_at, snapshot. Credentials are already masked when the
        export policy masks them.
    view: `full` or `executive`.
    redacted: Whether credentials were masked.
    """

    report: Dict[str, Any]
    view: str
    redacted: bool


class ReportResult(TypedDict, total=False):
    """
    Output of a report format handler: `content` for text (UTF-8), or
    `content_base64` for bytes.
    """

    content: str
    content_base64: str


class ImportRequest(TypedDict):
    """
    Input of an importer: the file the user picked.
    """

    filename: str
    content_base64: str


class ImportResult(TypedDict):
    """
    Output of an importer: HAR 1.2 entries. Phantom checks them exactly
    like the entries of a HAR file the user imports.
    """

    entries: List[Dict[str, Any]]


class RenderRequest(TypedDict):
    """
    Input of a body renderer.

    media_type: The body's media type, without parameters.
    body: The body as text (UTF-8 with replacement characters).
    body_base64: The body's bytes.
    headers: The message's headers as [name, value] pairs.
    masked: Whether credentials in the body were masked.
    """

    media_type: str
    body: str
    body_base64: str
    headers: List[List[str]]
    masked: bool


class RenderResult(TypedDict):
    """
    Output of a body renderer: plain text, shown as is (never as HTML).
    """

    text: str


class Ticket(TypedDict):
    """
    A ticket the user reviewed, credentials already masked.
    """

    title:    str
    body:     str
    labels:   List[str]
    severity: str
    cwe:      Optional[int]


class AdapterConfig(TypedDict):
    """
    The tracker's settings, without its credential.
    """

    base_url: str
    project:  str
    account:  Optional[str]


class AdapterRequest(TypedDict):
    """
    Input of a service adapter's build handler.
    """

    ticket: Ticket
    config: AdapterConfig


class AdapterCall(TypedDict, total=False):
    """
    Output of a build handler: the request Phantom makes. `path` is below
    the tracker address; Phantom adds the credential, so `headers` never
    holds Authorization, Cookie or Host.
    """

    method:  str
    path:    str
    headers: Dict[str, str]
    json:    Any


class AdapterAnswer(TypedDict):
    """
    Input of a parse handler: the service's JSON answer to a successful
    request, and the tracker's settings.
    """

    status: int
    json:   Any
    config: AdapterConfig


class AdapterIssue(TypedDict, total=False):
    """
    Output of a parse handler: the issue's key and address.
    """

    key:    str
    url:    str
    closed: bool


def file_bytes(request: ImportRequest) -> bytes:
    """
    The imported file's bytes.
    """

    return base64.b64decode(request['content_base64'])


def body_bytes(request: RenderRequest) -> bytes:
    """
    The rendered body's bytes.
    """

    return base64.b64decode(request['body_base64'])


def bytes_result(data: bytes) -> ReportResult:
    """
    A report result holding bytes.
    """

    return {'content_base64': base64.b64encode(data).decode('ascii')}


def _headers(pairs: Optional[Sequence[Tuple[str, str]]]) -> List[Dict[str, str]]:
    """
    HAR header objects from name/value pairs.
    """

    return [{'name': name, 'value': value} for name, value in pairs or ()]


def har_entry(
    method:           str,
    url:              str,
    status:           int,
    started:          str,
    request_headers:  Optional[Sequence[Tuple[str, str]]] = None,
    response_headers: Optional[Sequence[Tuple[str, str]]] = None,
    request_body:     Optional[str] = None,
    response_body:    Optional[str] = None,
    response_type:    str = '',
    http_version:     str = 'HTTP/1.1',
    time_ms:          float = 0,
) -> Dict[str, Any]:
    """
    One HAR 1.2 entry from plain values.

    Args:
        method: Request method.
        url: Absolute URL.
        status: Response status code (0 when there was no response).
        started: ISO 8601 time the request started, e.g.
            `2026-01-31T10:00:00.000Z`.
        request_headers: Request headers as (name, value) pairs.
        response_headers: Response headers as (name, value) pairs.
        request_body: Request body text, if any.
        response_body: Response body text, if any.
        response_type: Response media type.
        http_version: HTTP version.
        time_ms: Total time in milliseconds.
    """

    request: Dict[str, Any] = {
        'method':      method,
        'url':         url,
        'httpVersion': http_version,
        'headers':     _headers(request_headers),
        'queryString': [],
        'cookies':     [],
        'headersSize': -1,
        'bodySize':    len((request_body or '').encode('utf-8')) if request_body is not None else 0,
    }

    if request_body is not None:
        request_type = next((value for name, value in request_headers or () if name.lower() == 'content-type'), '')
        request['postData'] = {'mimeType': request_type, 'text': request_body}

    content: Dict[str, Any] = {'size': len((response_body or '').encode('utf-8')), 'mimeType': response_type}

    if response_body is not None:
        content['text'] = response_body

    return {
        'startedDateTime': started,
        'time':            time_ms,
        'request':         request,
        'response': {
            'status':      status,
            'statusText':  '',
            'httpVersion': http_version,
            'headers':     _headers(response_headers),
            'cookies':     [],
            'content':     content,
            'redirectURL': '',
            'headersSize': -1,
            'bodySize':    content['size'],
        },
        'cache':   {},
        'timings': {'send': 0, 'wait': time_ms, 'receive': 0},
    }
