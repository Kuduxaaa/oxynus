"""
Fake upstream proxies for tests: an HTTP proxy (CONNECT and absolute-form
requests) and a SOCKS5 proxy, each on its own event loop in a thread.
Both send the name `site.test` to 127.0.0.1, because loopback names
never go upstream, and record what they were asked for.
"""

import asyncio
import base64
import socket
import struct
import threading

from typing import Dict, List, Optional, Tuple


SITE = 'site.test'


def resolve(host: str) -> str:
    return '127.0.0.1' if host == SITE else host


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()

    except (ConnectionError, asyncio.CancelledError):
        pass

    finally:
        writer.close()


async def splice(client: Tuple[asyncio.StreamReader, asyncio.StreamWriter], server: Tuple[asyncio.StreamReader, asyncio.StreamWriter]) -> None:
    await asyncio.gather(pipe(client[0], server[1]), pipe(server[0], client[1]))


class FakeProxy:
    """
    A running fake proxy.

    Attributes:
        port: Listening port.
        requests: What it was asked for (`CONNECT host:port`,
            `GET http://...`, `SOCKS host:port`).
        auth: Credentials it saw, decoded, in order.
    """

    def __init__(self, kind: str, credentials: Optional[Tuple[str, str]] = None):
        self.kind = kind
        self.credentials = credentials
        self.requests: List[str] = []
        self.auth: List[str] = []
        self.port = 0

        self._loop = asyncio.new_event_loop()
        self._server: Optional[asyncio.AbstractServer] = None
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)

    def start(self) -> 'FakeProxy':
        self._thread.start()

        handler = self._http if self.kind == 'http' else self._socks
        future = asyncio.run_coroutine_threadsafe(asyncio.start_server(handler, '127.0.0.1', 0), self._loop)
        self._server = future.result(5)
        self.port = self._server.sockets[0].getsockname()[1]

        return self

    def stop(self) -> None:
        async def close() -> None:
            self._server.close()
            await self._server.wait_closed()

        asyncio.run_coroutine_threadsafe(close(), self._loop).result(5)
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(5)

    async def _http(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        line = (await reader.readline()).decode('latin-1').strip()
        headers: Dict[str, str] = {}
        raw: List[bytes] = []

        while (header := await reader.readline()) not in (b'\r\n', b''):
            name, _, value = header.decode('latin-1').partition(':')
            headers[name.strip().lower()] = value.strip()

            if name.strip().lower() != 'proxy-authorization':
                raw.append(header)

        self.requests.append(line)

        if 'proxy-authorization' in headers:
            self.auth.append(base64.b64decode(headers['proxy-authorization'].split(' ', 1)[1]).decode())

        method, target, version = line.split(' ', 2)

        if method == 'CONNECT':
            host, _, port = target.rpartition(':')
            upstream = await asyncio.open_connection(resolve(host.strip('[]')), int(port))
            writer.write(b'HTTP/1.1 200 Connection established\r\n\r\n')
            await writer.drain()
            await splice((reader, writer), upstream)

            return

        rest = target.split('://', 1)[1]
        authority, _, path = rest.partition('/')
        host, _, port = authority.partition(':')
        upstream = await asyncio.open_connection(resolve(host), int(port or 80))
        upstream[1].write(f'{method} /{path} {version}\r\n'.encode() + b''.join(raw) + b'\r\n')
        await upstream[1].drain()
        await splice((reader, writer), upstream)

    async def _socks(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        _version, count = await reader.readexactly(2)
        methods = await reader.readexactly(count)

        if self.credentials:
            if 2 not in methods:
                writer.write(b'\x05\xff')
                writer.close()
                return

            writer.write(b'\x05\x02')
            await writer.drain()
            await reader.readexactly(1)
            user = (await reader.readexactly((await reader.readexactly(1))[0])).decode()
            password = (await reader.readexactly((await reader.readexactly(1))[0])).decode()
            self.auth.append(f'{user}:{password}')
            ok = (user, password) == self.credentials
            writer.write(b'\x01' + (b'\x00' if ok else b'\x01'))
            await writer.drain()

            if not ok:
                writer.close()
                return

        else:
            writer.write(b'\x05\x00')
            await writer.drain()

        _version, _command, _reserved, kind = await reader.readexactly(4)

        if kind == 3:
            host = (await reader.readexactly((await reader.readexactly(1))[0])).decode()

        elif kind == 1:
            host = socket.inet_ntoa(await reader.readexactly(4))

        else:
            host = socket.inet_ntop(socket.AF_INET6, await reader.readexactly(16))

        port = struct.unpack('>H', await reader.readexactly(2))[0]
        self.requests.append(f'SOCKS {host}:{port}')

        try:
            upstream = await asyncio.open_connection(resolve(host), port)

        except OSError:
            writer.write(b'\x05\x05\x00\x01' + b'\x00' * 6)
            writer.close()
            return

        writer.write(b'\x05\x00\x00\x01' + b'\x00' * 6)
        await writer.drain()
        await splice((reader, writer), upstream)
