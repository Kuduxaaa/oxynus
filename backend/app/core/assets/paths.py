"""
Normalized paths and path templates of endpoints.

A path is normalized (query and fragment dropped, dot segments resolved,
repeated and trailing slashes removed) and then templated: a segment
that identifies one object rather than naming a route becomes `{id}`.
Identifier segments are numbers, UUIDs, hex runs of 16 or more (hashes,
object ids) and tokens of 20 or more characters with letters and at
least three digits. Route names such as `v2`, `oauth2` or `index.html`
stay as written.
"""

import re

from typing import List
from urllib.parse import unquote


PLACEHOLDER = '{id}'

NUMBER = re.compile(r'^[0-9]+$')

UUID = re.compile(r'^[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}$', re.I)

HEX_RUN = re.compile(r'[0-9a-f]{16,}', re.I)

TOKEN = re.compile(r'^[A-Za-z0-9_\-=.~+]{20,}$')

TEMPLATE = re.compile(r'^\{[a-zA-Z_][a-zA-Z0-9_]*\}$')

MAX_PATH_CHARS = 1_024

MAX_SEGMENTS = 32


def segments(path: str) -> List[str]:
    """
    The non-empty segments of a path, dot segments resolved.

    Args:
        path: Raw path, possibly with a query or fragment.

    Returns:
        Segments in order.
    """

    raw = path.split('?', 1)[0].split('#', 1)[0]
    found: List[str] = []

    for part in raw.split('/'):
        if part in ('', '.'):
            continue

        if part == '..':
            if found:
                found.pop()

            continue

        found.append(part)

    return found[:MAX_SEGMENTS]


def normalize_path(path: str) -> str:
    """
    A path without query, fragment, dot segments, empty segments or a
    trailing slash; `/` for the root.
    """

    return ('/' + '/'.join(segments(path)))[:MAX_PATH_CHARS]


def is_identifier(segment: str) -> bool:
    """
    Whether a path segment names one object rather than a route.

    Args:
        segment: One segment, percent-encoded or not.

    Returns:
        True for numbers, UUIDs, hex runs of 16+ and long mixed tokens.
    """

    value = unquote(segment)

    if TEMPLATE.match(value):
        return True

    if NUMBER.match(value) or UUID.match(value) or HEX_RUN.search(value):
        return True

    digits = sum(character.isdigit() for character in value)

    return bool(TOKEN.match(value)) and digits >= 3 and any(character.isalpha() for character in value)


def template_path(path: str) -> str:
    """
    The path template of a path: identifier segments become `{id}`.

    Args:
        path: Raw or normalized path.

    Returns:
        Template such as `/users/{id}/orders`.
    """

    parts = [PLACEHOLDER if is_identifier(part) else part for part in segments(path)]

    return ('/' + '/'.join(parts))[:MAX_PATH_CHARS]


def openapi_template(path: str) -> str:
    """
    An OpenAPI path (`/users/{userId}`) in Phantom's template form, every
    parameter written `{id}`, so imported and observed endpoints share a
    key.
    """

    parts = [PLACEHOLDER if part.startswith('{') and part.endswith('}') else part for part in segments(path)]

    return template_path('/' + '/'.join(parts))


def parameter_names(query: str, limit: int) -> List[str]:
    """
    Distinct names of a query string, in order, values left out.

    Args:
        query: Raw query without `?`.
        limit: Most names returned.

    Returns:
        Names, at most `limit`, each at most 128 characters.
    """

    names: List[str] = []

    for pair in (query or '').split('&'):
        name = unquote(pair.split('=', 1)[0]).strip()[:128]

        if name and name not in names:
            names.append(name)

        if len(names) >= limit:
            break

    return names
