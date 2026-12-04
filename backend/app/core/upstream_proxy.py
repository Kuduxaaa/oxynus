"""
Upstream proxy: send research traffic through another proxy.

Phantom's own outgoing research requests (the intercepting proxy's
connections to sites, replay, Repeater, Intruder and scans) can go
through one upstream proxy, for example another intercepting proxy, a
corporate proxy, Tor or an SSH tunnel (`ssh -D`):

- `http://host:port` (or `https://`, TLS to the proxy) is an HTTP proxy:
  tunnels are opened with CONNECT and plain HTTP requests are sent to it
  in absolute form;
- `socks5://host:port` is a SOCKS5 proxy, which resolves names itself
  (so DNS goes through it too); `socks5h://` is accepted as the same.

Credentials go in the URL (`http://user:pass@host:port`). Loopback
destinations never go upstream, nor do hosts matching a bypass pattern
(`*.internal`, `10.*`, an exact name).

This module only connects; storage and the settings API live in
`app/services/upstream_proxy.py` and `app/runtime/upstream_proxy.py`.
"""

import asyncio
import base64
import fnmatch
import ipaddress
import ssl
import struct

from dataclasses import dataclass, field
from typing import Callable, Optional, Tuple
from urllib.parse import quote, unquote, urlsplit


SCHEMES = frozenset({'http', 'https', 'socks5', 'socks5h'})

MAX_BYPASS = 100


_source: Callable[[], Optional['UpstreamProxy']] = lambda: None


def use_upstream(source: Callable[[], Optional['UpstreamProxy']]) -> None:
    """
    Register where this process reads its upstream proxy from (the
    workstation's runtime, `app/runtime/upstream_proxy.py`).
    """

    global _source
    _source = source


def current_upstream() -> Optional['UpstreamProxy']:
    """
    The upstream proxy research traffic of this process goes through, or
    None to connect directly.
    """

    return _source()


class UpstreamProxyError(OSError):
    """
    The upstream proxy refused or failed to open a connection.
    """


@dataclass(frozen=True)
class UpstreamProxy:
    """
    One upstream proxy.

    Attributes:
        scheme: 'http', 'https' or 'socks5'.
        host: Proxy host.
        port: Proxy port.
        username: Optional user name.
        password: Optional password.
        bypass: Host patterns sent directly.
    """

    scheme:   str
    host:     str
    port:     int
    username: Optional[str] = None
    password: Optional[str] = None
    bypass:   Tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def parse(cls, url: str, bypass: Tuple[str, ...] = ()) -> 'UpstreamProxy':
        """
        Read a proxy URL.

        Raises:
            ValueError: When the URL is not a usable proxy address.
        """

        parts = urlsplit(url.strip())
        scheme = (parts.scheme or '').lower()

        if scheme not in SCHEMES:
            raise ValueError('use http://, https:// or socks5:// followed by host:port')

        if not parts.hostname:
            raise ValueError('the proxy address needs a host')

        try:
            port = parts.port

        except ValueError as error:
            raise ValueError('the proxy port is not a number between 1 and 65535') from error

        if port is None:
            port = {'http': 8080, 'https': 443}.get(scheme, 1080)

        if parts.path not in ('', '/') or parts.query or parts.fragment:
            raise ValueError('the proxy address is only scheme://host:port')

        if len(bypass) > MAX_BYPASS:
            raise ValueError(f'at most {MAX_BYPASS} bypass patterns')

        return cls(
            scheme   = 'socks5' if scheme == 'socks5h' else scheme,
            host     = parts.hostname,
            port     = port,
            username = unquote(parts.username) if parts.username else None,
            password = unquote(parts.password) if parts.password else None,
            bypass   = tuple(pattern.strip().lower() for pattern in bypass if pattern.strip()),
        )

    @property
    def socks(self) -> bool:
        return self.scheme == 'socks5'

    def url(self, credentials: bool = True) -> str:
        """
        The proxy as a URL, with or without its credentials.
        """

        auth = ''

        if credentials and self.username:
            auth = quote(self.username, safe='')

            if self.password:
                auth += ':' + quote(self.password, safe='')

            auth += '@'

        host = f'[{self.host}]' if ':' in self.host else self.host
        scheme = 'socks5h' if self.socks and credentials else self.scheme

        return f'{scheme}://{auth}{host}:{self.port}'

    def applies(self, host: str) -> bool:
        """
        Whether traffic to a host goes through this proxy.
        """

        name = host.strip('[]').lower()

        if not name or name == 'localhost' or name.endswith('.localhost'):
            return False

        try:
            if ipaddress.ip_address(name).is_loopback:
                return False

        except ValueError:
            pass

        return not any(name == pattern or fnmatch.fnmatchcase(name, pattern) for pattern in self.bypass)


async def open_tunnel(proxy: UpstreamProxy, host: str, port: int, timeout: float) -> Tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """
    A raw TCP stream to `host:port` through the proxy; start TLS on it
    yourself (`writer.start_tls`) for an HTTPS site.

    Raises:
        UpstreamProxyError: The proxy refused the connection.
        asyncio.TimeoutError: The proxy did not answer in time.
        OSError: The proxy could not be reached.
    """

    async def connect() -> Tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        context = ssl.create_default_context() if proxy.scheme == 'https' else None
        reader, writer = await asyncio.open_connection(proxy.host, proxy.port, ssl=context, server_hostname=proxy.host if context else None)

        try:
            if proxy.socks:
                await _socks5(reader, writer, proxy, host, port)

            else:
                await _connect(reader, writer, proxy, host, port)

        except BaseException:
            writer.close()
            raise

        return reader, writer

    return await asyncio.wait_for(connect(), timeout=timeout)


def basic_auth(proxy: UpstreamProxy) -> Optional[str]:
    """
    The Proxy-Authorization value for an HTTP proxy with credentials.
    """

    if not proxy.username:
        return None

    token = base64.b64encode(f'{proxy.username}:{proxy.password or ""}'.encode()).decode()

    return f'Basic {token}'


async def _connect(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, proxy: UpstreamProxy, host: str, port: int) -> None:
    """
    Open a tunnel through an HTTP proxy with CONNECT.
    """

    authority = f'[{host}]:{port}' if ':' in host else f'{host}:{port}'
    lines = [f'CONNECT {authority} HTTP/1.1', f'Host: {authority}']
    auth = basic_auth(proxy)

    if auth:
        lines.append(f'Proxy-Authorization: {auth}')

    writer.write(('\r\n'.join(lines) + '\r\n\r\n').encode())
    await writer.drain()

    status = await reader.readline()
    parts = status.decode('latin-1').split(' ', 2)

    while (line := await reader.readline()) not in (b'\r\n', b'\n', b''):
        pass

    if len(parts) < 2 or not parts[1].startswith('2'):
        reason = status.decode('latin-1').strip() or 'no answer'
        raise UpstreamProxyError(f'The upstream proxy refused the tunnel to {authority}: {reason}')


SOCKS_ERRORS = {
    1: 'general failure',
    2: 'connection not allowed by its rules',
    3: 'network unreachable',
    4: 'host unreachable',
    5: 'connection refused',
    6: 'TTL expired',
    7: 'command not supported',
    8: 'address type not supported',
}


async def _socks5(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, proxy: UpstreamProxy, host: str, port: int) -> None:
    """
    Open a connection through a SOCKS5 proxy (RFC 1928, user/password
    authentication RFC 1929), letting the proxy resolve the name.
    """

    methods = b'\x00\x02' if proxy.username else b'\x00'
    writer.write(b'\x05' + bytes([len(methods)]) + methods)
    await writer.drain()

    version, method = await reader.readexactly(2)

    if version != 5 or method == 0xFF:
        raise UpstreamProxyError('The SOCKS proxy accepts none of the offered authentication methods')

    if method == 2:
        user = (proxy.username or '').encode()
        password = (proxy.password or '').encode()

        writer.write(b'\x01' + bytes([len(user)]) + user + bytes([len(password)]) + password)
        await writer.drain()

        _version, status = await reader.readexactly(2)

        if status != 0:
            raise UpstreamProxyError('The SOCKS proxy refused the user name or password')

    name = host.strip('[]')

    try:
        address = ipaddress.ip_address(name)
        target = (b'\x01' if address.version == 4 else b'\x04') + address.packed

    except ValueError:
        encoded = name.encode('idna')
        target = b'\x03' + bytes([len(encoded)]) + encoded

    writer.write(b'\x05\x01\x00' + target + struct.pack('>H', port))
    await writer.drain()

    version, reply, _reserved, kind = await reader.readexactly(4)

    if version != 5 or reply != 0:
        raise UpstreamProxyError(f'The SOCKS proxy could not reach {name}:{port}: {SOCKS_ERRORS.get(reply, f"error {reply}")}')

    if kind == 1:
        await reader.readexactly(4 + 2)

    elif kind == 4:
        await reader.readexactly(16 + 2)

    elif kind == 3:
        length = (await reader.readexactly(1))[0]
        await reader.readexactly(length + 2)

    else:
        raise UpstreamProxyError('The SOCKS proxy sent an unknown address type')
