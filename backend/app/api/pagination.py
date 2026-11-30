"""
One way to page (`docs/reference/api-conventions.md`, "Lists"): every
paged list answers `next_cursor` and takes it back as `cursor`.

Lists that continue by a number (`next_before_id`, `next_before`,
`next_after_seq`, `next_offset`) keep that field; this middleware adds
`next_cursor`, an opaque token naming the parameter and value, to their
GET answers, and turns `cursor=<token>` on a request back into that
parameter. Lists that already answer `next_cursor` take it as `cursor`
themselves. Tokens are only accepted by a route of the same parameter.
"""

import base64
import json

from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode

from starlette.types import ASGIApp, Message, Receive, Scope, Send


PREFIX = 'pc1.'

NUMERIC = {
    'next_before_id': 'before_id',
    'next_before':    'before',
    'next_after_seq': 'after_seq',
    'next_offset':    'offset',
}

MAX_REWRITE = 4 * 1024 * 1024


def encode(param: str, value: Any) -> str:
    raw = json.dumps({'p': param, 'v': value}, separators=(',', ':')).encode()

    return PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip('=')


def decode(token: str) -> Optional[Tuple[str, Any]]:
    """
    (parameter, value) of a token, or None when it is not one.
    """

    if not token.startswith(PREFIX):
        return None

    body = token[len(PREFIX):]

    try:
        data = json.loads(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4)))
    except (ValueError, TypeError):
        return None

    if not isinstance(data, dict) or data.get('p') not in NUMERIC.values() or not isinstance(data.get('v'), int):
        return None

    return data['p'], data['v']


def rewrite_query(query: bytes) -> bytes:
    """
    The query with a `cursor=<token>` replaced by the parameter it names.
    """

    pairs: List[Tuple[str, str]] = parse_qsl(query.decode('latin-1'), keep_blank_values=True)
    token = next((value for key, value in pairs if key == 'cursor'), None)
    decoded = decode(token) if token else None

    if decoded is None:
        return query

    param, value = decoded
    kept = [(key, value_) for key, value_ in pairs if key not in ('cursor', param)]

    return urlencode([*kept, (param, str(value))]).encode('latin-1')


def with_cursor(document: Any) -> Optional[Dict[str, Any]]:
    """
    The document with `next_cursor` added, or None when nothing changes.
    """

    if not isinstance(document, dict) or 'next_cursor' in document:
        return None

    for field, param in NUMERIC.items():
        if field in document:
            value = document[field]
            document['next_cursor'] = encode(param, value) if isinstance(value, int) and not isinstance(value, bool) else None

            return document

    return None


class PaginationMiddleware:
    """
    ASGI middleware giving numeric-continuation lists `next_cursor` and
    `cursor`.
    """

    def __init__(self, app: ASGIApp, prefix: str):
        self.app = app
        self.prefix = prefix

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope['type'] != 'http' or scope['method'] != 'GET' or not scope['path'].startswith(self.prefix):
            await self.app(scope, receive, send)
            return

        scope = dict(scope)
        scope['query_string'] = rewrite_query(scope.get('query_string', b''))

        start: Dict[str, Any] = {}
        chunks: List[bytes] = []
        passing = False

        async def capture(message: Message) -> None:
            nonlocal passing

            if message['type'] == 'http.response.start':
                headers = dict((key.lower(), value) for key, value in message.get('headers', []))
                json_body = headers.get(b'content-type', b'').startswith(b'application/json')
                passing = not json_body or message.get('status') != 200

                if passing:
                    await send(message)
                else:
                    start.update(message)

                return

            if passing:
                await send(message)
                return

            chunks.append(message.get('body', b''))

            if message.get('more_body'):
                if sum(len(chunk) for chunk in chunks) > MAX_REWRITE:
                    passing = True
                    await send(start)
                    await send({'type': 'http.response.body', 'body': b''.join(chunks), 'more_body': True})

                return

            body = b''.join(chunks)

            try:
                changed = with_cursor(json.loads(body)) if body else None
            except ValueError:
                changed = None

            if changed is not None:
                body = json.dumps(changed, separators=(',', ':'), ensure_ascii=False).encode()
                start['headers'] = [(key, value) for key, value in start.get('headers', []) if key.lower() != b'content-length'] + [(b'content-length', str(len(body)).encode())]

            await send(start)
            await send({'type': 'http.response.body', 'body': body})

        await self.app(scope, receive, capture)
