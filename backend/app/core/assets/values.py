"""
Assets typed by a person: manual entries and inventory imports.

`parse_value` turns a type and the text a researcher wrote into a draft
with its canonical key, or raises `ValueError` with a message that names
what is wrong. Host types are decided by the host itself: `example.com`
is always a domain and `api.example.com` a subdomain, whichever of the
three was asked for.
"""

import re

from typing import Any, Dict, Optional
from urllib.parse import urlsplit

from app.core.assets.drafts import AssetDraft
from app.core.assets.hosts import canonical_host, canonical_ip
from app.core.assets.keys import DEFAULT_PORTS, api_draft, endpoint_draft, host_draft, parameter_draft, service_draft, technology_draft, websocket_draft
from app.core.assets.types import HOST_TYPES, AssetType


METHOD = re.compile(r'^[A-Za-z][A-Za-z0-9_-]{0,15}$')

FINGERPRINT = re.compile(r'^[0-9a-f]{64}$')

EMAIL = re.compile(r'^[^@\s]{1,64}@([^@\s]{1,253})$')

SERVICE = re.compile(r'^(?P<host>\[[^\]]+\]|[^:/\s]+):(?P<port>\d{1,5})(?:/(?P<protocol>[a-z0-9-]{1,16}))?$', re.I)


def split_url(value: str, schemes: tuple = ('http', 'https')) -> tuple:
    """
    (scheme, host, port, path, query) of an absolute URL.

    Raises:
        ValueError: The value is not an absolute URL with a valid host.
    """

    parts = urlsplit(value.strip())
    scheme = parts.scheme.lower()

    if scheme not in schemes:
        raise ValueError(f'Expected a {"/".join(schemes)} URL')

    host = canonical_host(parts.hostname or '')

    if host is None:
        raise ValueError('The URL has no valid host')

    try:
        port = parts.port or DEFAULT_PORTS.get(scheme, 443)

    except ValueError as error:
        raise ValueError('The URL has an invalid port') from error

    return scheme, host, port, parts.path or '/', parts.query


def parse_host(value: str) -> AssetDraft:
    """
    A domain, subdomain or ip from a host, `host:port` or URL.
    """

    text = value.strip()
    candidate = text if canonical_ip(text) else urlsplit(text if '://' in text else f'//{text}').hostname or text
    draft = host_draft(candidate)

    if draft is None:
        raise ValueError('Not a valid host name or IP address')

    return draft


def parse_service(value: str) -> AssetDraft:
    """
    A service from `host:port[/protocol]` or a URL.
    """

    text = value.strip()

    if '://' in text:
        scheme, host, port, _path, _query = split_url(text, ('http', 'https', 'ws', 'wss', 'ftp', 'ssh'))

        return service_draft(host, port, scheme)

    match = SERVICE.match(text)
    host = canonical_host(match.group('host')) if match else None

    if match is None or host is None or not 0 < int(match.group('port')) < 65536:
        raise ValueError('Expected host:port, host:port/protocol or a URL')

    return service_draft(host, int(match.group('port')), match.group('protocol') or 'tcp')


def parse_endpoint(value: str, method: Optional[str] = None) -> AssetDraft:
    """
    An endpoint from `METHOD URL` or a URL (method GET unless given).
    """

    text = value.strip()
    head, _, rest = text.partition(' ')

    if rest and METHOD.match(head):
        method, text = head, rest.strip()

    scheme, host, port, path, _query = split_url(text)

    return endpoint_draft(method or 'GET', scheme, host, port, path, templated=True)


def parse_value(type: AssetType, value: str, extra: Optional[Dict[str, Any]] = None) -> AssetDraft:
    """
    A typed draft from what a researcher wrote.

    Args:
        type: Requested type.
        value: Text as written (host, URL, `host:port`, name...).
        extra: Optional facts by type: `method` for endpoints, `name` and
            `location` for parameters, `kind` and `title` for APIs.

    Returns:
        The draft with its canonical key.

    Raises:
        ValueError: The value does not describe an asset of the type.
    """

    extra = extra or {}
    text = (value or '').strip()

    if not text:
        raise ValueError('The value is empty')

    if type in HOST_TYPES:
        return parse_host(text)

    if type == AssetType.SERVICE:
        return parse_service(text)

    if type == AssetType.ENDPOINT:
        return parse_endpoint(text, extra.get('method'))

    if type == AssetType.WEBSOCKET:
        scheme, host, port, path, _query = split_url(text, ('ws', 'wss', 'http', 'https'))

        return websocket_draft(scheme, host, port, path)

    if type == AssetType.PARAMETER:
        url, _, name = text.rpartition('#')
        name = name or str(extra.get('name') or '')

        if not url or not name:
            raise ValueError('Expected <endpoint URL>#<parameter name>')

        return parameter_draft(parse_endpoint(url, extra.get('method')), name, str(extra.get('location') or 'query'))

    if type == AssetType.API:
        scheme, host, port, path, _query = split_url(text)
        kind = str(extra.get('kind') or 'rest').lower()

        return api_draft(kind if kind in ('openapi', 'graphql', 'rest') else 'rest', scheme, host, port, path, extra.get('title'))

    if type == AssetType.TECHNOLOGY:
        draft = technology_draft(text)

        if draft is None:
            raise ValueError('The technology name has no letters or digits')

        return draft

    return parse_other(type, text)


def parse_other(type: AssetType, text: str) -> AssetDraft:
    """
    Certificates, e-mail addresses, repositories and cloud resources.
    """

    if type == AssetType.CERTIFICATE:
        fingerprint = text.lower().replace(':', '').removeprefix('sha256/')

        if not FINGERPRINT.match(fingerprint):
            raise ValueError('Expected a SHA-256 certificate fingerprint (64 hex digits)')

        return AssetDraft(type, fingerprint, fingerprint, attributes={'sha256': fingerprint})

    if type == AssetType.EMAIL:
        match = EMAIL.match(text.lower())
        host = canonical_host(match.group(1)) if match else None

        if match is None or host is None:
            raise ValueError('Not a valid e-mail address')

        address = f'{text.lower().split("@", 1)[0]}@{host}'

        return AssetDraft(type, address, address, host=host)

    if type == AssetType.REPOSITORY:
        scheme, host, _port, path, _query = split_url(text if '://' in text else f'https://{text}')
        name = path.strip('/').removesuffix('.git')

        if not name:
            raise ValueError('Expected a repository URL such as https://github.com/owner/name')

        key = f'{host}/{name.lower()}'

        return AssetDraft(type, key, f'{scheme}://{host}/{name}', host=host)

    return AssetDraft(type, text[:512], text)
