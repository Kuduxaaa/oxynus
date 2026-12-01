"""
Burp Suite XML import: each `<item>` of a "Save items" export becomes
one HAR entry. Requests and responses are stored raw (base64 or text);
they are split into the start line, headers and body here. Bodies that
are not UTF-8 travel as base64, so binary responses survive.

The file is parsed without resolving external entities (the standard
library parser never fetches them); Phantom then checks every entry
exactly like a HAR import.
"""

import base64
import xml.etree.ElementTree as ElementTree

from datetime import datetime, timezone
from typing import List, Optional, Tuple

import phantom_plugin as sdk


def raw(item, tag: str) -> bytes:
    """
    The raw bytes of `<request>` or `<response>`.
    """

    node = item.find(tag)

    if node is None or not node.text:
        return b''

    if node.get('base64') == 'true':
        return base64.b64decode(node.text)

    return node.text.encode('utf-8')


def split(message: bytes) -> Tuple[str, List[Tuple[str, str]], bytes]:
    """
    Start line, header pairs and body of a raw HTTP message.
    """

    for separator in (b'\r\n\r\n', b'\n\n'):
        if separator in message:
            head, body = message.split(separator, 1)
            break
    else:
        head, body = message, b''

    lines = head.decode('iso-8859-1').splitlines()
    headers = []

    for line in lines[1:]:
        name, _, value = line.partition(':')

        if name.strip():
            headers.append((name.strip(), value.strip()))

    return (lines[0] if lines else ''), headers, body


def started(item) -> str:
    """
    The item's time as ISO 8601 (Burp writes `Mon Jan 01 10:00:00 UTC 2024`).
    """

    text = (item.findtext('time') or '').strip()

    for pattern in ('%a %b %d %H:%M:%S %Z %Y', '%a %b %d %H:%M:%S %Y'):
        try:
            return datetime.strptime(text, pattern).replace(tzinfo=timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')

        except ValueError:
            continue

    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def header(headers: List[Tuple[str, str]], name: str) -> str:
    """
    One header's value, or ''.
    """

    return next((value for key, value in headers if key.lower() == name), '')


def text_or_none(body: bytes) -> Optional[str]:
    """
    The body as text when it is UTF-8.
    """

    try:
        return body.decode('utf-8')

    except UnicodeDecodeError:
        return None


def entry(item) -> dict:
    """
    One Burp item as a HAR entry.
    """

    request_line, request_headers, request_body = split(raw(item, 'request'))
    response = raw(item, 'response')
    status_line, response_headers, response_body = split(response) if response else ('', [], b'')

    parts = request_line.split(' ')
    method = parts[0] if parts and parts[0] else (item.findtext('method') or 'GET')
    version = parts[2] if len(parts) > 2 else 'HTTP/1.1'
    status = int(item.findtext('status') or 0) if (item.findtext('status') or '').isdigit() else 0

    request_text = text_or_none(request_body) if request_body else None
    response_text = text_or_none(response_body)

    result = sdk.har_entry(
        method           = method,
        url              = (item.findtext('url') or '').strip(),
        status           = status,
        started          = started(item),
        request_headers  = request_headers,
        response_headers = response_headers,
        request_body     = request_text if request_text is not None else (request_body.decode('utf-8', 'replace') if request_body else None),
        response_body    = response_text if response else None,
        response_type    = header(response_headers, 'content-type'),
        http_version     = version,
    )

    if response and response_text is None:
        result['response']['content'] = {
            'size':     len(response_body),
            'mimeType': header(response_headers, 'content-type'),
            'text':     base64.b64encode(response_body).decode('ascii'),
            'encoding': 'base64',
        }

    if status_line.startswith('HTTP/'):
        result['response']['statusText'] = status_line.split(' ', 2)[2] if status_line.count(' ') >= 2 else ''

    return result


def import_items(request: sdk.ImportRequest) -> sdk.ImportResult:
    """
    Every item of the file.
    """

    root = ElementTree.fromstring(sdk.file_bytes(request))

    if root.tag != 'items':
        raise ValueError('not a Burp Suite items export (the root element is not <items>)')

    return {'entries': [entry(item) for item in root.iter('item')]}
