"""
Canonical keys: one builder per asset type.

Two observations are the same asset when they build the same key:

| Type | Key |
|---|---|
| domain, subdomain, ip | canonical host (`app.core.assets.hosts`) |
| service | `host:port/protocol` |
| endpoint | `METHOD scheme://host:port/template` |
| websocket | `ws(s)://host:port/template` |
| parameter | `<endpoint key>#location:name` |
| api | `kind:scheme://host:port/base` |
| technology | lower-case name |
| certificate | SHA-256 fingerprint, lower-case hex |
| email | lower-case address |
| repository | `host/owner/name` |
| cloud_resource | the identifier as written |
"""

import re

from typing import Any, Optional

from app.core.assets.drafts import AssetDraft
from app.core.assets.hosts import canonical_host, host_type, url_host
from app.core.assets.paths import openapi_template, template_path
from app.core.assets.types import AssetType


DEFAULT_PORTS = {'http': 80, 'https': 443, 'ws': 80, 'wss': 443}

TECH_NAME = re.compile(r'[^a-z0-9.+#_-]+')


def host_draft(host: str, confidence: float = 1.0) -> Optional[AssetDraft]:
    """
    The host asset (domain, subdomain or ip) of a host, or None when it
    is not a valid host.
    """

    canonical = canonical_host(host)

    if canonical is None:
        return None

    kind, _domain = host_type(canonical)

    return AssetDraft(kind, canonical, canonical, host=canonical, confidence=confidence)


def domain_draft(host: str, confidence: float = 1.0) -> Optional[AssetDraft]:
    """
    The registrable domain asset above a subdomain, or None for a domain
    or an address.
    """

    kind, domain = host_type(host)

    if kind != AssetType.SUBDOMAIN or domain is None:
        return None

    return AssetDraft(AssetType.DOMAIN, domain, domain, host=domain, confidence=confidence)


def origin(scheme: str, host: str, port: int) -> str:
    """
    `scheme://host[:port]`, the port left out when it is the default.
    """

    shown = '' if DEFAULT_PORTS.get(scheme) == port else f':{port}'

    return f'{scheme}://{url_host(host)}{shown}'


def service_draft(host: str, port: int, protocol: str, confidence: float = 1.0) -> AssetDraft:
    """
    A service: a port of a host and the protocol it speaks.
    """

    protocol = protocol.lower()[:16]
    key = f'{url_host(host)}:{port}/{protocol}'

    return AssetDraft(
        AssetType.SERVICE, key, key, host=host, confidence=confidence,
        attributes={'host': host, 'port': port, 'protocol': protocol},
    )


def endpoint_draft(method: str, scheme: str, host: str, port: int, path: str, confidence: float = 1.0, templated: bool = False) -> AssetDraft:
    """
    An endpoint: a method on a path template of an origin.

    Args:
        method: HTTP method (upper-cased here).
        scheme: `http` or `https`.
        host: Canonical host.
        port: Port.
        path: Raw path, or a template when `templated`.
        confidence: Evidence confidence.
        templated: The path is an OpenAPI template (`{name}` segments).

    Returns:
        The draft.
    """

    method = method.upper()[:16]
    template = openapi_template(path) if templated else template_path(path)
    key = f'{method} {scheme}://{url_host(host)}:{port}{template}'
    value = f'{method} {origin(scheme, host, port)}{template}'
    attributes = {'method': method, 'scheme': scheme, 'host': host, 'port': port, 'path': template}

    return AssetDraft(AssetType.ENDPOINT, key, value, host=host, confidence=confidence, attributes=attributes)


def websocket_draft(scheme: str, host: str, port: int, path: str, confidence: float = 1.0) -> AssetDraft:
    """
    A WebSocket endpoint (`ws` / `wss`).
    """

    scheme = 'wss' if scheme in ('https', 'wss') else 'ws'
    template = template_path(path)
    key = f'{scheme}://{url_host(host)}:{port}{template}'

    return AssetDraft(
        AssetType.WEBSOCKET, key, f'{origin(scheme, host, port)}{template}', host=host, confidence=confidence,
        attributes={'scheme': scheme, 'host': host, 'port': port, 'path': template},
    )


def parameter_draft(endpoint: AssetDraft, name: str, location: str = 'query', confidence: float = 1.0) -> AssetDraft:
    """
    A parameter of an endpoint (`query`, `body`, `path`, `header` or
    `cookie`).
    """

    name = name.strip()[:128]
    key = f'{endpoint.key}#{location}:{name}'

    return AssetDraft(
        AssetType.PARAMETER, key, f'{name} ({location}) on {endpoint.value}', host=endpoint.host, confidence=confidence,
        attributes={'name': name, 'location': location, 'endpoint': endpoint.key},
    )


def api_draft(kind: str, scheme: str, host: str, port: int, base: str, title: Optional[str] = None, confidence: float = 1.0) -> AssetDraft:
    """
    An API description or entry point: `openapi`, `graphql` or `rest`.
    """

    base_path = template_path(base or '/')
    key = f'{kind}:{scheme}://{url_host(host)}:{port}{base_path}'
    value = f'{kind} {origin(scheme, host, port)}{base_path}' + (f' ({title[:120]})' if title else '')
    attributes: dict[str, Any] = {'kind': kind, 'scheme': scheme, 'host': host, 'port': port, 'base': base_path}

    if title:
        attributes['title'] = title[:200]

    return AssetDraft(AssetType.API, key, value, host=host, confidence=confidence, attributes=attributes)


def technology_key(name: str) -> str:
    """
    The canonical key of a technology name: lower-case, spaces as `-`.
    """

    return TECH_NAME.sub('-', name.strip().lower()).strip('-')[:64]


def technology_draft(name: str, confidence: float = 1.0) -> Optional[AssetDraft]:
    """
    A technology, shared by every host that uses it; the version lives on
    each host's `uses` edge.
    """

    key = technology_key(name)

    if not key:
        return None

    return AssetDraft(AssetType.TECHNOLOGY, key, name.strip()[:64], confidence=confidence, attributes={'name': name.strip()[:64]})
