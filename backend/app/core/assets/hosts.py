"""
Canonical hosts: names in lower-case punycode, addresses in their
compressed form, and the registrable domain a name belongs to.

The registrable domain is found with a small built-in suffix list (the
common generic and country second-level suffixes such as `co.uk` or
`com.au`), not the full Public Suffix List: `docs/guides/assets.md` documents
the approximation. A name the list does not cover is split at its last
two labels.
"""

import ipaddress
import re

from typing import Optional, Tuple

from app.core.assets.types import AssetType
from app.core.scope_patterns import normalize_host


LABEL = re.compile(r'^(?!-)[a-z0-9_-]{1,63}(?<!-)$')

MAX_HOST_CHARS = 253

SECOND_LEVEL = frozenset({'ac', 'co', 'com', 'edu', 'gov', 'net', 'org', 'mil', 'ne', 'or', 'go', 'gob', 'nic', 'ltd', 'plc', 'sch', 'nom'})
"""
Second-level labels that, under a two-letter country code, are part of
the public suffix (`example.co.uk`, `example.com.au`).
"""

MULTI_SUFFIXES = frozenset({
    'github.io', 'gitlab.io', 'herokuapp.com', 'azurewebsites.net', 'cloudfront.net',
    'appspot.com', 'vercel.app', 'netlify.app', 'pages.dev', 'workers.dev',
    'blogspot.com', 'firebaseapp.com', 'web.app', 's3.amazonaws.com',
})
"""
Hosting suffixes under which every name belongs to a different owner.
"""


def canonical_ip(value: str) -> Optional[str]:
    """
    The compressed form of an IP literal (IPv4-mapped IPv6 as IPv4), or
    None when the value is not one.

    Args:
        value: Candidate, optionally bracketed.

    Returns:
        Canonical address or None.
    """

    candidate = value.strip().strip('[]')

    try:
        address = ipaddress.ip_address(candidate)

    except ValueError:
        return None

    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped.compressed

    return address.compressed


def canonical_host(value: str) -> Optional[str]:
    """
    The canonical form of a host name or address, or None when it is not
    a valid host.

    Args:
        value: Host as captured or typed (any case, Unicode, trailing dot,
            IPv6 brackets).

    Returns:
        Lower-case ASCII name or canonical address.
    """

    if not value or len(value) > MAX_HOST_CHARS + 2:
        return None

    address = canonical_ip(value)

    if address is not None:
        return address

    host = normalize_host(value)

    if not host or len(host) > MAX_HOST_CHARS or not host.isascii():
        return None

    if not all(LABEL.match(label) for label in host.split('.')):
        return None

    return host


def is_ip(host: str) -> bool:
    """
    Whether a canonical host is an address.
    """

    return canonical_ip(host) is not None


def registrable_domain(host: str) -> Optional[str]:
    """
    The registrable domain of a canonical name (`a.b.example.co.uk` ->
    `example.co.uk`), or None for an address or a single label.

    Args:
        host: Canonical host.

    Returns:
        Registrable domain or None.
    """

    if is_ip(host) or '.' not in host:
        return None

    labels = host.split('.')

    for size in (3, 2):
        if len(labels) > size and '.'.join(labels[-size:]) in MULTI_SUFFIXES:
            return '.'.join(labels[-size - 1:])

    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in SECOND_LEVEL:
        return '.'.join(labels[-3:])

    return '.'.join(labels[-2:])


def host_type(host: str) -> Tuple[AssetType, Optional[str]]:
    """
    The asset type of a canonical host and its registrable domain.

    Args:
        host: Canonical host.

    Returns:
        (`ip`, None), (`domain`, host) for a registrable name itself, or
        (`subdomain`, its domain).
    """

    if is_ip(host):
        return AssetType.IP, None

    domain = registrable_domain(host)

    if domain is None or domain == host:
        return AssetType.DOMAIN, None

    return AssetType.SUBDOMAIN, domain


def url_host(host: str) -> str:
    """
    A host as written in a URL: IPv6 addresses in brackets.
    """

    return f'[{host}]' if ':' in host else host
