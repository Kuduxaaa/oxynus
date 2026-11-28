"""
Where Phantom may send a request to a model provider
(`docs/agents/model-providers.md`, "Egress guard").

Pure policy, no I/O: the transport (`app.agents.providers.transport`)
resolves the host for every new connection and asks `check_address` about
each address it got, so the decision is made on the address actually
connected to (DNS rebinding cannot swap it afterwards).

- A **remote** provider is reached over `https` only, and every address
  its host resolves to must be public.
- A **local** provider is reached at exactly the host and port the user
  authorised (`http` allowed), and only on loopback or private addresses.
- Link-local addresses (cloud metadata included), multicast, unspecified
  and reserved addresses are refused for both.
- Phantom's own API and proxy ports are refused on any non-public address,
  so provider traffic never reaches the workstation itself or its
  interception proxy.
"""

import ipaddress

from dataclasses import dataclass, field
from typing import FrozenSet, Literal, Optional, Union
from urllib.parse import urlsplit

from app.core.exceptions import EgressRefusedError


Mode = Literal['remote', 'local']

IPAddress = Union[ipaddress.IPv4Address, ipaddress.IPv6Address]

DEFAULT_PORTS = {'http': 80, 'https': 443}

CGNAT = ipaddress.ip_network('100.64.0.0/10')

NAT64 = ipaddress.ip_network('64:ff9b::/96')

PRIVATE = tuple(ipaddress.ip_network(network) for network in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', 'fc00::/7'))

METADATA = frozenset({
    ipaddress.ip_address('169.254.169.254'),
    ipaddress.ip_address('169.254.170.2'),
    ipaddress.ip_address('100.100.100.200'),
    ipaddress.ip_address('168.63.129.16'),
    ipaddress.ip_address('fd00:ec2::254'),
})


@dataclass(frozen=True)
class EgressRule:
    """
    The egress rule of one provider.

    Attributes:
        mode: `remote` or `local`.
        host: Authorised host of a local provider.
        port: Authorised port of a local provider.
        refused_ports: Phantom's own API and proxy ports.
    """

    mode:          Mode
    host:          Optional[str] = None
    port:          Optional[int] = None
    refused_ports: FrozenSet[int] = field(default_factory=frozenset)


@dataclass(frozen=True)
class Endpoint:
    """
    A checked destination.

    Attributes:
        scheme: `http` or `https`.
        host: Host name or address, lower case, without brackets.
        port: Effective port.
    """

    scheme: str
    host:   str
    port:   int


def refuse(message: str, reason: str, **details) -> EgressRefusedError:
    """
    The error of a refused destination (`egress_refused`).
    """

    return EgressRefusedError(message, details={'reason': reason, **details})


def unwrap(address: IPAddress) -> IPAddress:
    """
    The IPv4 address behind an IPv4-mapped or NAT64 IPv6 address.
    """

    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped is not None:
            return address.ipv4_mapped

        if address in NAT64:
            return ipaddress.IPv4Address(int(address) & 0xFFFFFFFF)

    return address


def classify(raw: Union[str, IPAddress]) -> str:
    """
    The class of an address.

    Returns:
        One of metadata, link_local, unspecified, multicast, loopback,
        private (RFC 1918 and IPv6 unique local only), cgnat, reserved
        (documentation, benchmarking, future use and every other
        non-global range), public.
    """

    address = unwrap(ipaddress.ip_address(raw) if isinstance(raw, str) else raw)

    if address in METADATA:
        return 'metadata'

    if address.is_link_local:
        return 'link_local'

    if address.is_unspecified:
        return 'unspecified'

    if address.is_multicast:
        return 'multicast'

    if address.is_loopback:
        return 'loopback'

    if isinstance(address, ipaddress.IPv4Address) and address in CGNAT:
        return 'cgnat'

    if any(address in network for network in PRIVATE if network.version == address.version):
        return 'private'

    if address.is_reserved or address.is_private or not address.is_global:
        return 'reserved'

    return 'public'


ALWAYS_REFUSED = frozenset({'metadata', 'link_local', 'unspecified', 'multicast', 'reserved'})

LOCAL_CLASSES = frozenset({'loopback', 'private'})


def check_url(url: str, rule: EgressRule) -> Endpoint:
    """
    Check a URL before anything is resolved.

    Raises:
        EgressRefusedError: `egress_refused`.
    """

    parts = urlsplit(url.strip())
    scheme = (parts.scheme or '').lower()

    if scheme not in DEFAULT_PORTS:
        raise refuse('Provider URLs use http or https', 'scheme', scheme=scheme)

    if parts.username or parts.password:
        raise refuse('Provider URLs cannot carry credentials', 'userinfo')

    host = (parts.hostname or '').lower().rstrip('.')

    try:
        port = parts.port or DEFAULT_PORTS[scheme]

    except ValueError:
        raise refuse('The port is not valid', 'port') from None

    if not host:
        raise refuse('The URL has no host', 'host')

    if rule.mode == 'remote' and scheme != 'https':
        raise refuse('Remote providers are reached over https only', 'scheme', scheme=scheme)

    if rule.mode == 'local' and (host != (rule.host or '').lower().rstrip('.') or port != rule.port):
        raise refuse('Local providers are reached only at the host and port you authorised', 'not_authorised', host=host, port=port)

    literal = literal_address(host)

    if literal is not None:
        check_address(literal, port, rule)

    return Endpoint(scheme=scheme, host=host, port=port)


def literal_address(host: str) -> Optional[IPAddress]:
    """
    The address a host names literally, if it is one.
    """

    try:
        return ipaddress.ip_address(host.strip('[]'))

    except ValueError:
        return None


def check_address(raw: Union[str, IPAddress], port: int, rule: EgressRule) -> str:
    """
    Check one resolved address of a destination.

    Returns:
        The address class.

    Raises:
        EgressRefusedError: `egress_refused`.
    """

    kind = classify(raw)
    address = str(raw)

    if kind in ALWAYS_REFUSED:
        raise refuse(f'Provider requests to {kind.replace("_", "-")} addresses are refused', kind, address=address)

    if kind != 'public' and port in rule.refused_ports:
        raise refuse("Provider requests cannot reach Phantom's own API or proxy port", 'own_port', port=port)

    if rule.mode == 'remote' and kind != 'public':
        raise refuse(f'A remote provider resolved to a {kind} address; mark it local to use it', kind, address=address)

    if rule.mode == 'local' and kind not in LOCAL_CLASSES:
        raise refuse('A local provider must resolve to a loopback or private address', kind, address=address)

    return kind


def local_host_allowed(host: str) -> bool:
    """
    Whether a host typed for a local provider can be authorised: a name
    (checked when resolved) or a loopback or private address.
    """

    literal = literal_address(host)

    return literal is None or classify(literal) in LOCAL_CLASSES
