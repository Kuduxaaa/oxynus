"""
HAR name/value lists derived from stored messages.

Headers are written in their stored order with duplicates kept. The
`cookies` and `queryString` arrays are derived from the headers and the
URL being written, so a redacted export derives them from the redacted
values and never leaks what the headers hide.
"""

from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import parse_qsl


Pairs = Iterable[Tuple[str, str]]

NameValue = Dict[str, Any]


def name_values(pairs: Pairs) -> List[NameValue]:
    """
    Header pairs as a HAR list.

    Args:
        pairs: Ordered (name, value) pairs.

    Returns:
        [{name, value}] in the same order.
    """

    return [{'name': name, 'value': value} for name, value in pairs]


def header(pairs: Pairs, name: str) -> Optional[str]:
    """
    First value of a header.

    Args:
        pairs: Ordered (name, value) pairs.
        name: Lower-case header name.

    Returns:
        The value, or None.
    """

    for key, value in pairs:
        if key.lower() == name:
            return value

    return None


def query_string(query: Optional[str]) -> List[NameValue]:
    """
    The HAR `queryString` of a query.

    Args:
        query: Query string without `?`, as written to the URL.

    Returns:
        [{name, value}] with percent-escapes decoded.
    """

    if not query:
        return []

    return [{'name': name, 'value': value} for name, value in parse_qsl(query, keep_blank_values=True)]


def request_cookies(pairs: Pairs) -> List[NameValue]:
    """
    Cookies a request sent, from its Cookie headers.

    Args:
        pairs: Request header pairs.

    Returns:
        [{name, value}] in header order.
    """

    cookies: List[NameValue] = []

    for name, value in pairs:
        if name.lower() != 'cookie':
            continue

        for part in value.split(';'):
            key, sep, item = part.strip().partition('=')

            if key and sep:
                cookies.append({'name': key, 'value': item})

    return cookies


def set_cookie(value: str) -> Optional[NameValue]:
    """
    One Set-Cookie header as a HAR cookie.

    Args:
        value: Header value.

    Returns:
        {name, value, path?, domain?, expires?, httpOnly, secure,
        sameSite?}, or None when the value has no name=value pair.
    """

    first, *attributes = value.split(';')
    name, sep, item = first.strip().partition('=')

    if not name or not sep:
        return None

    cookie: NameValue = {'name': name, 'value': item, 'httpOnly': False, 'secure': False}

    for attribute in attributes:
        key, _, setting = attribute.strip().partition('=')
        key = key.lower()

        if key in ('path', 'domain', 'expires'):
            cookie[key] = setting

        elif key == 'samesite':
            cookie['sameSite'] = setting

        elif key == 'httponly':
            cookie['httpOnly'] = True

        elif key == 'secure':
            cookie['secure'] = True

    return cookie


def response_cookies(pairs: Pairs) -> List[NameValue]:
    """
    Cookies a response set, from its Set-Cookie headers.

    Args:
        pairs: Response header pairs.

    Returns:
        HAR cookies in header order.
    """

    found = (set_cookie(value) for name, value in pairs if name.lower() == 'set-cookie')

    return [cookie for cookie in found if cookie is not None]


def form_params(text: str) -> List[NameValue]:
    """
    The HAR `params` of an urlencoded form body.

    Args:
        text: Body text.

    Returns:
        [{name, value}] with escapes decoded.
    """

    return [{'name': name, 'value': value} for name, value in parse_qsl(text, keep_blank_values=True)]
