"""
Replace credentials in text and header values with placeholders.

The placeholder names the kind and the length of what was hidden, e.g.
`•••••••• (Bearer, 36 chars)`, so a reader still knows what was there.
Lengths count UTF-16 code units, as the interface does.
"""

from typing import Iterable, List, Tuple

from app.core.redaction.patterns import auth_scheme, js_trim
from app.core.redaction.spans import find_secrets


MASK = '••••••••'


def text_length(value: str) -> int:
    """
    Length of a string as JavaScript counts it.

    Args:
        value: Text.

    Returns:
        Number of UTF-16 code units.
    """

    return len(value.encode('utf-16-le')) // 2


def placeholder(secret: str, kind: str = 'secret') -> str:
    """
    The text shown instead of a secret.

    Args:
        secret: Hidden text.
        kind: Label of the hidden value.

    Returns:
        For example `•••••••• (cookie, 1,024 chars)`.
    """

    return f'{MASK} ({kind}, {text_length(secret):,} chars)'


def mask_value(value: str) -> str:
    """
    Mask a whole header value, keeping its authentication scheme.

    Args:
        value: Header value.

    Returns:
        For example `Bearer •••••••• (Bearer, 5 chars)`.
    """

    trimmed = js_trim(value)
    scheme = auth_scheme(trimmed)
    secret = trimmed[len(scheme):]

    return f'{scheme}{placeholder(secret, scheme.strip() or "secret")}'


def redact_text(text: str) -> str:
    """
    Replace every credential in a block of text with its placeholder.

    Args:
        text: Text such as a raw HTTP message, a log line or a URL.

    Returns:
        The text with credentials masked; the input is returned unchanged
        when it holds none.
    """

    spans = find_secrets(text)

    if not spans:
        return text

    parts: List[str] = []
    last = 0

    for span in spans:
        parts.append(text[last:span.start])
        parts.append(placeholder(text[span.start:span.end], span.kind))

        last = span.end

    parts.append(text[last:])

    return ''.join(parts)


def redact_url(url: str) -> str:
    """
    Mask sensitive query parameters and token formats in a URL.

    Args:
        url: Absolute URL, path or path with query.

    Returns:
        The URL with credentials masked.
    """

    return redact_text(url)


def redact_query(query: str) -> str:
    """
    Mask sensitive parameters in a query string given without its `?`.

    Args:
        query: Query string, e.g. `user=a&token=b`.

    Returns:
        The query with credentials masked.
    """

    return redact_text(f'?{query}')[1:]


def redact_header(name: str, value: str) -> str:
    """
    Mask one header value the way the header line is masked in text.

    Cookie headers keep cookie names; authorization headers keep their
    scheme; other values are scanned for parameters and token formats.

    Args:
        name: Header name.
        value: Header value.

    Returns:
        The masked value.
    """

    prefix = f'{name}: '
    masked = redact_text(f'{prefix}{value}')

    if masked.startswith(prefix):
        return masked[len(prefix):]

    return mask_value(value)


def redact_headers(headers: Iterable[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """
    Mask the values of ordered header pairs.

    Args:
        headers: [(name, value)] pairs.

    Returns:
        New pairs with the same names and masked values.
    """

    return [(name, redact_header(name, value)) for name, value in headers]
