"""
Message-level WebSocket relay of the plain proxy path.

aiohttp answers the client's upgrade and opens a second connection
upstream; messages are relayed one by one in both directions. Automatic
ping answers and close handling are off on both sides, so pings, pongs
and close codes travel end to end instead of being answered by the proxy.

With a session capture, every relayed message is recorded as it crossed
the upstream connection: the client's messages as sent upstream, the
server's as received. When the server starts the close handshake, the
close frame the proxy sends back upstream is recorded as the client's.
"""

import asyncio

from typing import Any, Optional

import aiohttp

from aiohttp import web, WSMsgType

from app.core.websocket import Direction, Opcode, WsSessionCapture


CLOSE_WAIT = 10.0

UNSENDABLE_CODES = frozenset({0, 1005, 1006, 1015})

RELAYED = {
    WSMsgType.TEXT:   Opcode.TEXT,
    WSMsgType.BINARY: Opcode.BINARY,
    WSMsgType.PING:   Opcode.PING,
    WSMsgType.PONG:   Opcode.PONG,
}


def is_websocket_upgrade(request: web.Request) -> bool:
    """
    Detect whether the inbound request is a WebSocket upgrade.
    """

    upgrade    = request.headers.get('Upgrade', '').lower()
    connection = request.headers.get('Connection', '').lower()

    return upgrade == 'websocket' and 'upgrade' in connection


def sendable(code: Optional[int]) -> int:
    """
    A close code that may be sent on the wire (1000 for codes that may not).
    """

    return 1000 if code is None or code in UNSENDABLE_CODES else int(code)


async def send(destination: Any, kind: WSMsgType, data: Any) -> bytes:
    """
    Relay one data or control message.

    Returns:
        Its payload bytes.
    """

    if kind == WSMsgType.TEXT:
        await destination.send_str(data)

        return data.encode('utf-8')

    if kind == WSMsgType.BINARY:
        await destination.send_bytes(data)

    elif kind == WSMsgType.PING:
        await destination.ping(data)

    else:
        await destination.pong(data)

    return bytes(data or b'')


async def _forward(
    source:      Any,
    destination: Any,
    direction:   Direction,
    upstream:    aiohttp.ClientWebSocketResponse,
    session:     Optional[WsSessionCapture],
) -> str:
    """
    Forward messages from one peer to the other until the close.

    Returns:
        'closed' after relaying the close handshake, 'closing' when the
        other task is closing, 'ended' when the source went away.
    """

    masked = direction == Direction.CLIENT
    other = Direction.SERVER if masked else Direction.CLIENT

    while True:
        message = await source.receive()

        if message.type in RELAYED:
            payload = await send(destination, message.type, message.data)

            if session is not None:
                session.record(direction, RELAYED[message.type], payload, masked)

            continue

        if message.type == WSMsgType.CLOSING:
            return 'closing'

        if message.type != WSMsgType.CLOSE:
            return 'ended'

        code, reason = message.data, message.extra or ''

        if session is not None:
            session.record_close(direction, code, reason or None, masked)

        await destination.close(code=sendable(code), message=reason.encode('utf-8'))

        reply = destination.close_code if destination is upstream else sendable(code)

        if session is not None and reply is not None:
            session.record_close(other, reply, None, not masked)

        await source.close(code=sendable(reply))

        return 'closed'


async def tunnel(
    client_ws:   web.WebSocketResponse,
    upstream_ws: aiohttp.ClientWebSocketResponse,
    session:     Optional[WsSessionCapture] = None,
) -> None:
    """
    Relay messages in both directions until the session ends.

    The task that sees the first close frame relays the whole close
    handshake; the other one stops and is waited for. When a peer goes
    away without a close handshake, the other task is cancelled.

    Args:
        client_ws: Client side.
        upstream_ws: Upstream side.
        session: Session capture, if frames are recorded.
    """

    tasks = [
        asyncio.create_task(_forward(client_ws, upstream_ws, Direction.CLIENT, upstream_ws, session)),
        asyncio.create_task(_forward(upstream_ws, client_ws, Direction.SERVER, upstream_ws, session)),
    ]

    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

    closing = any(not task.cancelled() and task.exception() is None and task.result() == 'closing' for task in done)

    if closing and pending:
        done, pending = await asyncio.wait(pending, timeout=CLOSE_WAIT)

    for task in pending:
        task.cancel()

    await asyncio.gather(*tasks, return_exceptions=True)
