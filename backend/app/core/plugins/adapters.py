"""
Service adapters (`docs/plugins/contracts.md`, Service adapters).

A service adapter lets a plugin send reviewed tickets to a service
Phantom has no built-in tracker for, without the plugin ever holding a
credential or a network connection:

1. the plugin's `build` handler gets the reviewed ticket (masked) and
   the tracker's non-secret settings, and returns the request to make:
   method, a path below the tracker's address, extra headers and a JSON
   body;
2. Phantom checks that request, adds the user's credential the way the
   manifest declares (`bearer`, `token`, `basic` or a named header) and
   sends it to the configured address through the egress guard;
3. the plugin's `parse` handler gets the status and JSON answer and
   returns the issue's key and address.

Anything the plugin asks for outside these limits is refused before a
byte leaves Phantom.
"""

import base64
import json
import re

from typing import Any, Dict, Optional, Tuple

from app.core.trackers import Issue, Request


METHODS = frozenset({'POST', 'PUT', 'PATCH'})
HEADER_NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9-]{0,63}$')
RESERVED = frozenset({
    'authorization', 'proxy-authorization', 'cookie', 'host', 'content-length', 'transfer-encoding',
    'connection', 'upgrade', 'te', 'trailer', 'expect', 'forwarded', 'x-forwarded-for', 'x-forwarded-host',
})
MAX_HEADERS = 16
MAX_BODY = 1_048_576
MAX_PATH = 1_000


class AdapterError(ValueError):
    """
    A plugin's request or answer Phantom will not use.
    """


def credential(auth: str, header: Optional[str], token: str, account: Optional[str]) -> Tuple[str, str]:
    """
    The header Phantom adds for the declared authentication.
    """

    if auth == 'bearer':
        return 'Authorization', f'Bearer {token}'

    if auth == 'token':
        return 'Authorization', f'Token {token}'

    if auth == 'basic':
        return 'Authorization', 'Basic ' + base64.b64encode(f'{account or ""}:{token}'.encode('utf-8')).decode('ascii')

    return header or 'X-Api-Key', token


def adapter_request(reply: Any, base: str, auth: Tuple[str, str]) -> Request:
    """
    The request a `build` handler asked for, checked.

    Raises:
        AdapterError: Not a request Phantom will send.
    """

    if not isinstance(reply, dict):
        raise AdapterError('build must return {"method", "path", "headers", "json"}')

    method = str(reply.get('method') or 'POST').upper()
    path = reply.get('path')
    headers = reply.get('headers') or {}
    body = reply.get('json', {})

    if method not in METHODS:
        raise AdapterError(f'method must be one of {", ".join(sorted(METHODS))}')

    if not isinstance(path, str) or not path.startswith('/') or path.startswith('//') or len(path) > MAX_PATH or any(char in path for char in ('\\', '\r', '\n', '#', ' ')) or '/../' in path + '/':
        raise AdapterError('path must be a path below the tracker address, such as /issues.json')

    if not isinstance(headers, dict) or len(headers) > MAX_HEADERS:
        raise AdapterError(f'headers must be an object of at most {MAX_HEADERS} entries')

    clean: Dict[str, str] = {}

    for name, value in headers.items():
        if not isinstance(name, str) or not HEADER_NAME.match(name) or name.lower() in RESERVED or name.lower() == auth[0].lower():
            raise AdapterError(f'header {name!r} cannot be set by a plugin')

        if not isinstance(value, str) or len(value) > 500 or '\r' in value or '\n' in value:
            raise AdapterError(f'header {name} must be a short single-line string')

        clean[name] = value

    try:
        size = len(json.dumps(body))

    except (TypeError, ValueError):
        raise AdapterError('json must be JSON-serialisable') from None

    if size > MAX_BODY:
        raise AdapterError('the body is larger than 1 MiB')

    headers = {'Accept': 'application/json', 'Content-Type': 'application/json', 'User-Agent': 'Phantom-Trackers/1', **clean, auth[0]: auth[1]}

    return Request(method, base.rstrip('/') + path, headers, body)


def adapter_issue(reply: Any) -> Issue:
    """
    The issue a `parse` handler read from the answer, checked.

    Raises:
        AdapterError: Not a key and an http(s) address.
    """

    if not isinstance(reply, dict):
        raise AdapterError('parse must return {"key", "url"}')

    key = reply.get('key')
    url = reply.get('url')

    if not isinstance(key, str) or not 0 < len(key) <= 60:
        raise AdapterError('key must be a string of 1 to 60 characters')

    if not isinstance(url, str) or not url.startswith(('https://', 'http://')) or len(url) > 500:
        raise AdapterError('url must be an http(s) address')

    return Issue(key, url, bool(reply.get('closed', False)))
