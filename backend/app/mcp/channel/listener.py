"""
The channel's listening loop: Bridge events in, channel events out.

Hello (protocol 1), then the event stream after the cursor, kept in
memory and sent as `Last-Event-ID` on every reconnect, so a dropped
connection never pushes a message twice and never skips one. Three
failed streams in a row switch to long polling for a while. Refusals
back off: `mcp_disabled` and a revoked or expired token are reported to
the session once and retried slowly.

Only the user's own messages are pushed: `sender.kind == "user"`, type
`text` or `attachment`, still `queued` for this agent (a message
already delivered, here or through the MCP inbox, is not replayed), each
once; the push is then acknowledged. A new session starts a little
behind the head of the event log (`LOOKBACK` events), so messages the
user wrote while Claude Code was closed arrive when it starts. Agent,
provider and system messages, including this agent's replies, never do.
"""

from collections import OrderedDict
from typing import Any, Mapping, Optional

import anyio
import httpx

from app.mcp.channel.client import BridgeClient, BridgeRefused
from app.mcp.channel.config import ChannelConfig
from app.mcp.channel.events import BridgeEvent, polled
from app.mcp.channel.outbox import Outbox, log
from app.mcp.channel.relay import PermissionRelay
from app.mcp.channel.states import ChannelState, State, state_of
from app.mcp.channel.text import message_params


PUSHED_TYPES = ('text', 'attachment')

MESSAGE_EVENTS = ('message.created', 'message.retried')

LOOKBACK = 200

REMEMBERED = 2000

POLL_ROUNDS = 20


class ChannelListener:
    """
    Bridge events to channel events.

    Attributes:
        config: Channel configuration.
        client: Bridge client.
        outbox: Writer to Claude Code.
        relay: Permission relay.
        cursor: Last stored event id seen.
        state: Connection state, reported on change.
    """

    def __init__(self, config: ChannelConfig, client: BridgeClient, outbox: Outbox, relay: PermissionRelay):
        self.config = config
        self.client = client
        self.outbox = outbox
        self.relay = relay
        self.cursor: Optional[int] = None
        self.pushed: 'OrderedDict[int, None]' = OrderedDict()
        self.state = ChannelState(outbox)
        self.stream_failures = 0

    async def run(self) -> None:
        """
        Listen until cancelled.
        """

        delay = 1.0

        while True:
            try:
                hello = await self.client.hello()

                if self.cursor is None:
                    self.cursor = max(int(hello.get('oldest_event_id') or 1) - 1, int(hello['resume_after']) - LOOKBACK, 0)

                await self.state.enter(State.CONNECTED)
                await self.listen()

                delay = 1.0

            except BridgeRefused as error:
                await self.state.enter(state_of(error.code, error.status))
                delay = 5.0 if error.code == 'mcp_disabled' else 30.0 if error.status in (401, 403) else min(delay * 2, 30.0)

            except (httpx.HTTPError, OSError) as error:
                await self.state.enter(State.OFFLINE, type(error).__name__)
                delay = min(delay * 2, 30.0)

            await anyio.sleep(delay)

    async def listen(self) -> None:
        """
        Read events until the stream ends; long-poll after repeated
        stream failures.

        Raises:
            BridgeRefused: Phantom refused (reported by `run`).
        """

        if self.stream_failures >= 3:
            for _round in range(POLL_ROUNDS):
                answer = await self.client.poll(self.cursor or 0, 25.0)

                for item in answer.get('events') or []:
                    await self.handle(polled(item))

                self.cursor = max(self.cursor or 0, int(answer.get('cursor') or 0))

            self.stream_failures = 0

            return

        try:
            async with self.client.stream(self.cursor or 0) as events:
                self.stream_failures = 0

                async for event in events:
                    if await self.handle(event):
                        return

        except (httpx.ReadTimeout, httpx.RemoteProtocolError, httpx.ConnectError):
            self.stream_failures += 1
            raise

    async def handle(self, event: BridgeEvent) -> bool:
        """
        Handle one event.

        Returns:
            True when the stream was closed by Phantom.

        Raises:
            BridgeRefused: The stream closed because MCP was turned off
                or the token was revoked.
        """

        if event.id is not None:
            self.cursor = max(self.cursor or 0, event.id)

        if event.type == 'stream.closed':
            reason = str(event.data.get('reason') or 'closed')

            raise BridgeRefused(503 if reason == 'mcp_disabled' else 401, reason, 'stream closed')

        payload = event.payload

        if event.type in MESSAGE_EVENTS and isinstance(payload.get('message'), dict):
            await self.deliver(payload['message'])

        elif event.type == 'approval.decided' and isinstance(payload.get('approval'), dict):
            await self.relay.decided(payload['approval'])

        return False

    def wanted(self, message: Mapping[str, Any]) -> bool:
        """
        Whether a message is the user's, waiting for this agent, and new.
        """

        sender = message.get('sender') if isinstance(message.get('sender'), dict) else {}

        return (
            sender.get('kind') == 'user'
            and message.get('type') in PUSHED_TYPES
            and message.get('delivery') == 'queued'
            and isinstance(message.get('id'), int)
            and message['id'] not in self.pushed
        )

    async def deliver(self, message: Mapping[str, Any]) -> bool:
        """
        Push a user message into the session and acknowledge it.

        Returns:
            Whether it was pushed.
        """

        if not self.wanted(message):
            return False

        self.pushed[message['id']] = None

        while len(self.pushed) > REMEMBERED:
            self.pushed.popitem(last=False)

        await self.outbox.channel(message_params(message, self.config.max_content))

        if isinstance(message.get('conversation_id'), int):
            self.relay.conversation_id = message['conversation_id']

        await self.delivered(message)

        return True

    async def delivered(self, message: Mapping[str, Any]) -> None:
        """
        Mark a pushed message delivered: acknowledge it, or, for a token
        without `bridge.update` (Read only), read it, which delivers it
        with `bridge.read` alone. Either way it is never pushed again.
        """

        try:
            await self.client.ack([message['id']])

            return

        except BridgeRefused as error:
            if error.status != 403:
                log(f'acknowledging message {message["id"]} failed ({error.code})')

                return

        except httpx.HTTPError as error:
            log(f'acknowledging message {message["id"]} failed ({type(error).__name__})')

            return

        try:
            await self.client.messages(message['conversation_id'], max(int(message.get('seq') or 1) - 1, 0), 1)

        except (BridgeRefused, httpx.HTTPError) as error:
            log(f'marking message {message["id"]} delivered failed ({getattr(error, "code", type(error).__name__)})')
