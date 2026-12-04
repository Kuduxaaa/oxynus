"""
Headers between HTTP/2 frames and captured exchanges.

HTTP/2 carries the request line in pseudo-headers (`:method`, `:scheme`,
`:authority`, `:path`) and the status in `:status`; the rest are lower
case and must not include connection-specific headers. A captured
exchange keeps the ordinary headers as text, exactly as they arrived;
the pseudo-headers become its method, URL and status. Headers sent on
are rebuilt from the (possibly edited) message: names lower-cased,
connection-specific ones dropped, `te` kept only as `trailers`, and
`content-length` set to the body actually sent when the body changed.
"""

from typing import Dict, List, Optional, Tuple

from app.core.proxy.capture import Headers
from app.core.proxy.h2.endpoint import RawHeaders


CONNECTION_SPECIFIC = frozenset({'connection', 'keep-alive', 'proxy-connection', 'transfer-encoding', 'upgrade', 'host'})


def split(raw: RawHeaders) -> Tuple[Dict[str, str], Headers]:
    """
    Pseudo-headers and ordinary headers, decoded as Latin-1 so every byte
    survives.
    """

    pseudo: Dict[str, str] = {}
    regular: Headers = []

    for name, value in raw:
        key = name.decode('latin-1')
        text = value.decode('latin-1')

        if key.startswith(':'):
            pseudo[key] = text

        else:
            regular.append((key, text))

    return pseudo, regular


def outgoing(headers: Headers, body: Optional[bytes] = None, length_changed: bool = False) -> RawHeaders:
    """
    Ordinary headers fit to send on an HTTP/2 stream.

    Args:
        headers: Headers of the message.
        body: The body that will be sent, when its length may have changed.
        length_changed: The body was edited, so `content-length` is
            rewritten to its length.
    """

    sent: RawHeaders = []
    had_length = False

    for name, value in headers:
        key = name.strip().lower()

        if not key or key.startswith(':') or key in CONNECTION_SPECIFIC:
            continue

        if key == 'te' and value.strip().lower() != 'trailers':
            continue

        if key == 'content-length':
            had_length = True

            if length_changed:
                continue

        sent.append((key.encode('latin-1'), value.encode('latin-1')))

    if length_changed and body is not None and (had_length or body):
        sent.append((b'content-length', str(len(body)).encode('ascii')))

    return sent


def request_head(method: str, authority: str, path: str) -> RawHeaders:
    return [
        (b':method', method.encode('latin-1')),
        (b':scheme', b'https'),
        (b':authority', authority.encode('latin-1')),
        (b':path', (path or '/').encode('latin-1')),
    ]


def status_head(status: int) -> RawHeaders:
    return [(b':status', str(status).encode('ascii'))]


def as_text(raw: RawHeaders) -> List[Tuple[str, str]]:
    return [(name.decode('latin-1'), value.decode('latin-1')) for name, value in raw]
