"""
Stopping the proxy does not wait on clients.

A request still in flight (an upstream that never answers) is cancelled
after `SHUTDOWN_TIMEOUT` instead of holding the listener open for
aiohttp's default minute, which kept a reloading API worker from exiting.
"""

import asyncio
import socket
import time

from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.server import SHUTDOWN_TIMEOUT, ProxyServer


def free_port() -> int:
    """
    A port nothing listens on right now.
    """

    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))

        return probe.getsockname()[1]


async def test_stop_cancels_a_request_in_flight(tmp_path) -> None:
    """
    With a request waiting on a silent upstream, `stop()` returns within
    a few seconds and the client sees its connection closed.
    """

    async def silent(_reader: asyncio.StreamReader, _writer: asyncio.StreamWriter) -> None:
        """
        Accept and never answer.
        """

        await asyncio.sleep(3600)

    upstream = await asyncio.start_server(silent, '127.0.0.1', 0)
    upstream_port = upstream.sockets[0].getsockname()[1]

    settings = ProxySettings(host='127.0.0.1', port=free_port(), read_timeout=600, total_timeout=600)
    server = ProxyServer(settings, certs=CertManager(str(tmp_path)))

    await server.start()

    reader, writer = await asyncio.open_connection('127.0.0.1', settings.port)
    writer.write(f'GET http://127.0.0.1:{upstream_port}/slow HTTP/1.1\r\nHost: 127.0.0.1:{upstream_port}\r\n\r\n'.encode())
    await writer.drain()
    await asyncio.sleep(0.5)

    started = time.monotonic()
    await server.stop()
    elapsed = time.monotonic() - started

    closed = await asyncio.wait_for(reader.read(), timeout=5)

    writer.close()
    upstream.close()

    assert elapsed < SHUTDOWN_TIMEOUT + 3
    assert not server.running
    assert b'200 OK' not in closed
