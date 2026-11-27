"""
Local listener addresses.

Lists the addresses the proxy listener may bind to using only the standard
library. Binding to anything but loopback exposes the intercepting proxy
to other machines on the network: anyone who can reach it can relay
traffic through it and read the interception CA.
"""

import ipaddress
import socket

from dataclasses import dataclass
from typing import List, Optional


ROUTE_PROBE = ('192.0.2.1', 9)


@dataclass(frozen=True)
class Interface:
    """
    A bindable local address.

    Attributes:
        address: IP address to bind.
        label: Human readable description.
    """

    address: str
    label:   str


def _ipv6_loopback_available() -> bool:
    """
    Whether ::1 can be bound on this machine.

    Returns:
        True when an IPv6 loopback socket can be opened.
    """

    if not socket.has_ipv6:
        return False

    try:
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as probe:
            probe.bind(('::1', 0))

        return True

    except OSError:
        return False


def _primary_address() -> Optional[str]:
    """
    IPv4 address of the default route.

    Connecting a UDP socket sends no packet; it only asks the kernel which
    local address would be used to reach a TEST-NET-1 address (RFC 5737).

    Returns:
        The address, or None without a default route.
    """

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(ROUTE_PROBE)
            address = probe.getsockname()[0]

    except OSError:
        return None

    return None if address.startswith(('0.', '127.')) else address


def _host_addresses() -> List[str]:
    """
    IPv4 addresses the machine's host name resolves to.

    Returns:
        Non-loopback addresses in resolution order.
    """

    try:
        records = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM)

    except OSError:
        return []

    addresses: List[str] = []

    for record in records:
        address = record[4][0]

        if not address.startswith('127.') and address not in addresses:
            addresses.append(address)

    return addresses


def local_interfaces() -> List[Interface]:
    """
    Addresses offered for the proxy listener.

    Returns:
        Loopback (IPv4, and IPv6 when available), all interfaces, then the
        machine's LAN IPv4 addresses with the primary one first.
    """

    interfaces = [Interface('127.0.0.1', 'Loopback (this machine only)')]

    if _ipv6_loopback_available():
        interfaces.append(Interface('::1', 'IPv6 loopback (this machine only)'))

    interfaces.append(Interface('0.0.0.0', 'All interfaces (reachable from the network)'))

    primary = _primary_address()

    if primary is not None:
        interfaces.append(Interface(primary, 'Primary network address'))

    for address in _host_addresses():
        if address != primary:
            interfaces.append(Interface(address, 'Network address'))

    return interfaces


def is_exposed(host: str) -> bool:
    """
    Whether a bind address is reachable from other machines.

    Args:
        host: Bind address.

    Returns:
        False only for loopback addresses and 'localhost'.
    """

    if host == 'localhost':
        return False

    try:
        return not ipaddress.ip_address(host).is_loopback

    except ValueError:
        return True


def local_address_for(host: str) -> str:
    """
    Address a local browser should use to reach a listener.

    Args:
        host: Bind address.

    Returns:
        127.0.0.1 (or ::1) for wildcard binds, otherwise the bind address.
    """

    if host == '0.0.0.0':
        return '127.0.0.1'

    if host == '::':
        return '::1'

    return host
