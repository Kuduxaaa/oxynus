"""
One model round of a turn: stream the answer into the conversation as
it arrives (text deltas coalesced into small pieces), collect the tool
calls and the usage, and retry once when a transient network error
happened before anything was produced.
"""

import asyncio

from typing import Optional

from app.agents.providers import Adapter
from app.agents.providers.types import ChatRequest, Collected, DoneEvent, ErrorEvent, TextDelta, ToolCallEvent, UsageEvent
from app.services.providers.turns.bridge_ops import TurnBridge


FLUSH_CHARS = 64

FLUSH_SECONDS = 0.08

RETRY_DELAY = 1.0


class RoundStream:
    """
    Streams one round into the conversation.

    Attributes:
        bridge: Bridge operations.
        conversation_id: Conversation.
        task_id: The turn's task.
        message_id: The streamed answer, once opened.
    """

    def __init__(self, bridge: TurnBridge, conversation_id: int, task_id: Optional[int]):
        self.bridge = bridge
        self.conversation_id = conversation_id
        self.task_id = task_id
        self.message_id: Optional[int] = None
        self.buffer = ''
        self.lock = asyncio.Lock()
        self.timer: Optional[asyncio.Task] = None

    async def write(self, text: str) -> None:
        """
        Add text: the first piece opens the message at once, later
        pieces are sent in small batches (by size, or after a short pause).
        """

        self.buffer += text

        if self.message_id is None or len(self.buffer) >= FLUSH_CHARS:
            await self.flush()

        elif self.timer is None or self.timer.done():
            self.timer = asyncio.get_running_loop().create_task(self.later())

    async def later(self) -> None:
        """
        Flush what is still buffered after a short pause.
        """

        await asyncio.sleep(FLUSH_SECONDS)
        await self.flush()

    async def flush(self) -> None:
        """
        Send what is buffered.
        """

        async with self.lock:
            if not self.buffer:
                return

            if self.message_id is None:
                self.message_id = await self.bridge.open_stream(self.conversation_id, self.task_id)

            text, self.buffer = self.buffer, ''

            await self.bridge.append(self.message_id, text)

    async def close(self) -> None:
        """
        Flush and store the answer, if any was streamed.
        """

        if self.timer is not None and not self.timer.done():
            self.timer.cancel()

        await self.flush()

        if self.message_id is not None:
            await self.bridge.finalize(self.message_id)
            self.message_id = None


async def once(adapter: Adapter, request: ChatRequest, stream: RoundStream) -> Collected:
    """
    Stream one answer.
    """

    got = Collected()

    async for event in adapter.stream(request):
        if isinstance(event, TextDelta):
            got.text += event.text
            await stream.write(event.text)

        elif isinstance(event, ToolCallEvent):
            got.calls.append(event.call)

        elif isinstance(event, UsageEvent):
            got.input_tokens = max(got.input_tokens, event.input_tokens)
            got.output_tokens = max(got.output_tokens, event.output_tokens)

        elif isinstance(event, DoneEvent):
            got.reason = event.reason

        elif isinstance(event, ErrorEvent):
            got.error = event

            break

    return got


async def run_round(adapter: Adapter, request: ChatRequest, stream: RoundStream) -> Collected:
    """
    Stream one answer, retrying once on a transient network error that
    happened before any text or call was produced.
    """

    got = await once(adapter, request, stream)

    if got.error is not None and got.error.transient and not got.text and not got.calls:
        await asyncio.sleep(RETRY_DELAY)

        got = await once(adapter, request, stream)

    await stream.close()

    return got
