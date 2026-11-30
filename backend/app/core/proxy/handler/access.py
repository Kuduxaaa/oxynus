"""
Who may use the proxy (`docs/guides/proxy/index.md`, Security).

The local browser always may. While the user has chosen an address other
machines can reach, they must send `Proxy-Authorization: Basic` with the
user `phantom` and the listener's password; anything else gets
`407 Proxy Authentication Required`, so the proxy never relays for
strangers. The header is hop-by-hop and is never forwarded upstream.
"""

import base64
import hmac
import ipaddress

from typing import Optional

from aiohttp import web


REALM = 'Phantom proxy'

USER = 'phantom'


def is_local_peer(request: web.BaseRequest) -> bool:
    """
    Whether the client connects from this machine.
    """

    peer = request.transport.get_extra_info('peername') if request.transport is not None else None
    address = peer[0] if peer else ''

    try:
        parsed = ipaddress.ip_address(str(address).split('%', 1)[0])

    except ValueError:
        return False

    mapped = getattr(parsed, 'ipv4_mapped', None)

    return parsed.is_loopback or (mapped is not None and mapped.is_loopback)


def authorized(header: Optional[str], credential: str) -> bool:
    """
    Whether a `Proxy-Authorization` value carries the listener's password.
    """

    if not header or not header.lower().startswith('basic '):
        return False

    try:
        user, _, password = base64.b64decode(header[6:].strip(), validate=True).decode('utf-8').partition(':')

    except (ValueError, UnicodeDecodeError):
        return False

    return hmac.compare_digest(user.encode(), USER.encode()) & hmac.compare_digest(password.encode(), credential.encode())


def refusal(request: web.BaseRequest, credential: Optional[str]) -> Optional[web.Response]:
    """
    The 407 answer for a client that may not use the proxy, or None.
    """

    if credential is None or is_local_peer(request) or authorized(request.headers.get('Proxy-Authorization'), credential):
        return None

    return web.Response(
        status  = 407,
        text    = 'Phantom proxy: authentication required. Configure your browser with the user and password shown in the proxy settings.\n',
        headers = {'Proxy-Authenticate': f'Basic realm="{REALM}", charset="UTF-8"'},
    )
