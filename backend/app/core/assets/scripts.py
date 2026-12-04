"""
Endpoints named inside JavaScript (`docs/guides/assets.md`, "Analyze
scripts").

A script often holds the API paths an application calls, including ones
no page links to. The text is searched for quoted strings that look like
endpoints:

- absolute `http(s)://host/path` URLs;
- root-relative paths (`/api/v1/users`, `/graphql`), which belong to the
  script's own origin.

A path must have at least one letter, no spaces or template noise, and
not end in a static file type (images, fonts, style sheets); string
fragments of minified code are dropped that way. At most MAX_PER_SCRIPT
endpoints are read from one script. Templates such as `${id}` or `:id`
become `{id}`.
"""

import re

from typing import List, NamedTuple, Optional
from urllib.parse import urlsplit

from app.core.capture.preset import is_static


QUOTED = re.compile(r'''["'`]((?:https?:)?//[^"'`\s<>]{3,300}|/[A-Za-z0-9_\-./{}:$%~@+=]{1,300})["'`]''')

TEMPLATE = re.compile(r'\$\{\s*([A-Za-z_][A-Za-z0-9_]*)?[^}]*\}|(?<=/):([A-Za-z_][A-Za-z0-9_]*)')

MAX_PER_SCRIPT = 500


class ScriptEndpoint(NamedTuple):
    """
    An endpoint a script names.

    Attributes:
        scheme: Scheme, or None for the script's own.
        host: Host, or None for the script's own.
        port: Port, or None for the scheme's default.
        path: Path, templates as `{name}`.
    """

    scheme: Optional[str]
    host:   Optional[str]
    port:   Optional[int]
    path:   str


def clean_path(path: str) -> Optional[str]:
    """
    A path fit to be an endpoint, or None.
    """

    path = TEMPLATE.sub(lambda match: '{' + (match.group(1) or match.group(2) or 'value') + '}', path)
    path = path.split('?', 1)[0].split('#', 1)[0]

    if len(path) < 2 or path.startswith('//') or '..' in path or not re.search(r'[A-Za-z]', path):
        return None

    if re.search(r'[$%]', path) or path.count('{') != path.count('}'):
        return None

    if is_static(path, None) or re.search(r'\.(?:js|mjs|map|html?|txt|xml|svg|json5)$', path, re.I):
        return None

    return path


def script_endpoints(text: str) -> List[ScriptEndpoint]:
    """
    The endpoints a script names, each once, in order of appearance.
    """

    found: List[ScriptEndpoint] = []
    seen = set()

    for match in QUOTED.finditer(text):
        value = match.group(1)

        if value.startswith('/') and not value.startswith('//'):
            path = clean_path(value)
            endpoint = ScriptEndpoint(None, None, None, path) if path else None

        else:
            try:
                parts = urlsplit(value if value.startswith('http') else 'https:' + value)
                port = parts.port

            except ValueError:
                continue

            path = clean_path(parts.path or '/') if parts.path not in ('', '/') else None
            endpoint = ScriptEndpoint(parts.scheme, (parts.hostname or '').lower(), port, path) if parts.hostname and path else None

        if endpoint is None or endpoint in seen:
            continue

        seen.add(endpoint)
        found.append(endpoint)

        if len(found) >= MAX_PER_SCRIPT:
            break

    return found
