"""
Which bounty scope items name a host (`docs/guides/assets.md`, "Program
scope"). A URL or domain item names its host; a wildcard `*.example.com`
names the domain and everything below it; an IP address or CIDR item
names the addresses in it. Other kinds (mobile apps, source code,
hardware) never match a host. Pure functions.
"""

import ipaddress

from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit


def item_host(identifier: str) -> str:
    text = identifier.strip().lower()

    if '://' in text:
        return (urlsplit(text).hostname or '').rstrip('.')

    return text.split('/', 1)[0].split(':', 1)[0].rstrip('.')


def as_network(identifier: str) -> Optional[ipaddress._BaseNetwork]:
    """
    The address or range an identifier writes, or None for a name.
    """

    try:
        return ipaddress.ip_network(identifier, strict=False)
    except ValueError:
        return None


def names_host(item: Dict[str, Any], host: str) -> bool:
    """
    Whether one scope item names `host`.
    """

    identifier = str(item.get('identifier') or '').strip().lower()
    kind = str(item.get('asset_type') or '').upper()
    host = host.strip().lower().rstrip('.')

    if not identifier or not host:
        return False

    network = as_network(identifier)

    if kind in ('CIDR', 'IP_ADDRESS') or network is not None:
        try:
            return network is not None and ipaddress.ip_address(host) in network
        except ValueError:
            return False

    if kind not in ('URL', 'WILDCARD', 'DOMAIN', 'API', 'OTHER', ''):
        return False

    if identifier.startswith('*.'):
        base = identifier[2:]

        return host == base or host.endswith(f'.{base}')

    return item_host(identifier) == host


def matching_items(items: List[Dict[str, Any]], host: Optional[str]) -> List[Dict[str, Any]]:
    """
    The scope items naming `host`, out-of-scope ones included, so an
    exclusion is never hidden.
    """

    if not host:
        return []

    return [item for item in items if names_host(item, host)]
