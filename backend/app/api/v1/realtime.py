"""
Realtime channel.

One WebSocket per client. The client chooses the vault it is looking at;
it receives that vault's events plus global events (vault list changes,
proxy status, intercept, signatures). Global events that concern a vault,
such as `intercept.held`, carry its id in their payload.

Protocol (JSON text frames):

    client -> {"op": "subscribe", "vault_id": 3}    switch vault (null = none)
    client -> {"op": "ping"}                        keepalive
    server -> {"type": "hello", ...}                after connect
    server -> {"type": "pong", ...}                 keepalive reply
    server -> {"type": "<event>", "vault_id": ..., "ts": ..., "data": {...}}

Browsers do not apply CORS to WebSockets, so the Origin header is checked
against the configured origins to prevent cross-site WebSocket hijacking.
"""

import asyncio
import json

from dataclasses import dataclass
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.core.events import Event, Subscription
from app.runtime.container import Container


router = APIRouter(tags=['realtime'])


@dataclass
class ClientState:
    """
    Per-connection subscription state.

    Attributes:
        vault_id: Vault whose events the client wants, or None.
    """

    vault_id: Optional[int] = None

    def wants(self, event: Event) -> bool:
        """
        Decide whether an event should be delivered.

        Args:
            event: Published event.

        Returns:
            True for global events and events of the subscribed vault.
        """

        return event.vault_id is None or event.vault_id == self.vault_id


def origin_allowed(websocket: WebSocket, container: Container) -> bool:
    """
    Check the Origin header of a WebSocket handshake.

    Non-browser clients send no Origin and are allowed; browsers must come
    from a configured origin.

    Args:
        websocket: Incoming connection.
        container: Runtime container with settings.

    Returns:
        True if the connection may proceed.
    """

    origin = websocket.headers.get('origin')

    return origin is None or origin in container.settings.CORS_ORIGINS


async def _pump_events(websocket: WebSocket, subscription: Subscription, state: ClientState) -> None:
    """
    Forward bus events to the client.

    Args:
        websocket: Client connection.
        subscription: Bus subscription.
        state: Client subscription state.
    """

    async for event in subscription:
        if state.wants(event):
            await websocket.send_text(json.dumps(event.to_message(), default=str))


async def _read_commands(websocket: WebSocket, state: ClientState) -> None:
    """
    Apply client commands until the client disconnects.

    Args:
        websocket: Client connection.
        state: Client subscription state.
    """

    while True:
        try:
            message = json.loads(await websocket.receive_text())

        except (ValueError, TypeError):
            continue

        if not isinstance(message, dict):
            continue

        if message.get('op') == 'subscribe':
            vault_id = message.get('vault_id')
            state.vault_id = vault_id if isinstance(vault_id, int) else None

            await websocket.send_json({'type': 'subscribed', 'vault_id': state.vault_id, 'data': {}})

        elif message.get('op') == 'ping':
            await websocket.send_json({'type': 'pong', 'vault_id': None, 'data': {}})


@router.websocket('/ws')
async def realtime(websocket: WebSocket) -> None:
    """
    Realtime event stream.

    Args:
        websocket: Client connection.
    """

    container: Container = websocket.app.state.container

    if not origin_allowed(websocket, container):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)

        return

    await websocket.accept()

    state = ClientState()
    subscription = container.bus.subscribe()

    await websocket.send_json({
        'type':     'hello',
        'vault_id': None,
        'data':     {'version': container.settings.VERSION},
    })

    pump = asyncio.create_task(_pump_events(websocket, subscription, state))
    reader = asyncio.create_task(_read_commands(websocket, state))

    try:
        await asyncio.wait({pump, reader}, return_when=asyncio.FIRST_COMPLETED)

    except WebSocketDisconnect:
        pass

    finally:
        subscription.close()

        for task in (pump, reader):
            task.cancel()

        await asyncio.gather(pump, reader, return_exceptions=True)
