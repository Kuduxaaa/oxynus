"""
A real, slow model provider on a loopback port, for the streaming tests.

One aiohttp server speaks the three wire formats Phantom's adapters
read, each answer streamed as `chunks` pieces `delay` seconds apart and
written to the socket as it is produced (chunked transfer encoding):

- OpenAI Chat Completions: `POST .../chat/completions`, `data:` chunks
  with `choices[0].delta.content`, then `[DONE]` (`done=False` omits it,
  like some compatible servers);
- Anthropic Messages: `POST .../v1/messages`, `message_start`,
  `content_block_delta` text deltas, `message_delta` usage,
  `message_stop`;
- Gemini: `POST .../models/{model}:streamGenerateContent?alt=sse`,
  `data:` lines with `\\r\\n` line breaks.

With `reasoning=True` the slow pieces are reasoning (`reasoning_content`,
`thinking_delta`, `thought: true` parts) and the answer follows at once,
the shape of a reasoning model or of a relay that buffers the answer
while it emulates tools.

`GET .../models` lists one model. Each request's path and the moments
every piece was written are recorded, so a test can compare when a piece
left the server with when it reached each layer of Phantom.
"""

import asyncio
import json
import threading
import time

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator, List, Optional

from aiohttp import web


MODEL = 'slow-model'


def piece(index: int) -> str:
    """
    The text of one streamed piece.
    """

    return f'word{index} '


@dataclass
class SlowProvider:
    """
    The running server.

    Attributes:
        port: Its loopback port.
        chunks: Pieces per answer.
        delay: Seconds between pieces.
        done: Send OpenAI's `[DONE]` sentinel.
        reasoning: Stream reasoning slowly, then the answer at once.
        paths: Paths requested.
        sent: Monotonic time each piece was written.
    """

    port:      int = 0
    chunks:    int = 12
    delay:     float = 0.08
    done:      bool = True
    reasoning: bool = False
    paths:     List[str] = field(default_factory=list)
    sent:      List[float] = field(default_factory=list)

    @property
    def text(self) -> str:
        """
        The whole answer.
        """

        return ''.join(piece(index) for index in range(self.chunks))

    def base(self, kind: str) -> str:
        """
        The base URL a provider of a kind uses.
        """

        root = f'http://127.0.0.1:{self.port}'

        return {'anthropic': root, 'gemini': f'{root}/v1beta'}.get(kind, f'{root}/v1')

    async def models(self, request: web.Request) -> web.Response:
        """
        One model, in every family's listing shape.
        """

        return web.json_response({'data': [{'id': MODEL}], 'models': [{'name': f'models/{MODEL}'}]})

    async def answer(self, request: web.Request) -> web.StreamResponse:
        """
        Stream the answer in the wire format of the path.
        """

        self.paths.append(request.path_qs)
        await request.read()

        response = web.StreamResponse(headers={'Content-Type': 'text/event-stream'})
        response.enable_chunked_encoding()
        await response.prepare(request)

        if request.path.endswith('chat/completions'):
            frames = self.openai()

        elif request.path.endswith('/messages'):
            frames = self.anthropic()

        else:
            frames = self.gemini()

        for frame, is_piece in frames:
            await response.write(frame.encode())

            if is_piece:
                self.sent.append(time.monotonic())
                await asyncio.sleep(self.delay)

        await response.write_eof()

        return response

    def pieces(self) -> Iterator[tuple]:
        """
        `(kind, text, slow)` of each piece: the answer, slowly; with
        `reasoning`, slow reasoning first and the answer at once after it
        (a reasoning model, or a relay that buffers the answer).
        """

        if self.reasoning:
            for index in range(self.chunks):
                yield 'reasoning', f'thought{index} ', True

        for index in range(self.chunks):
            yield 'text', piece(index), not self.reasoning

    def openai(self) -> Iterator[tuple]:
        """
        Chat Completions chunks (`reasoning_content` for reasoning).
        """

        for kind, text, slow in self.pieces():
            delta = {'reasoning_content': text} if kind == 'reasoning' else {'content': text}

            yield 'data: ' + json.dumps({'choices': [{'index': 0, 'delta': delta}]}) + '\n\n', slow

        yield 'data: ' + json.dumps({'choices': [{'index': 0, 'delta': {}, 'finish_reason': 'stop'}], 'usage': {'prompt_tokens': 3, 'completion_tokens': self.chunks}}) + '\n\n', False

        if self.done:
            yield 'data: [DONE]\n\n', False

    def anthropic(self) -> Iterator[tuple]:
        """
        Messages events (a `thinking` block for reasoning).
        """

        def event(name: str, data: dict) -> str:
            return f'event: {name}\ndata: {json.dumps({"type": name, **data})}\n\n'

        yield event('message_start', {'message': {'usage': {'input_tokens': 3}}}), False

        for kind, text, slow in self.pieces():
            index = 0 if kind == 'reasoning' else 1
            delta = {'type': 'thinking_delta', 'thinking': text} if kind == 'reasoning' else {'type': 'text_delta', 'text': text}

            yield event('content_block_delta', {'index': index, 'delta': delta}), slow

        yield event('content_block_stop', {'index': 1}), False
        yield event('message_delta', {'delta': {'stop_reason': 'end_turn'}, 'usage': {'output_tokens': self.chunks}}), False
        yield event('message_stop', {}), False

    def gemini(self) -> Iterator[tuple]:
        """
        streamGenerateContent events (`thought: true` parts for
        reasoning), `\r\n` line breaks.
        """

        for kind, text, slow in self.pieces():
            part = {'text': text, 'thought': True} if kind == 'reasoning' else {'text': text}

            yield 'data: ' + json.dumps({'candidates': [{'content': {'role': 'model', 'parts': [part]}}]}) + '\r\n\r\n', slow

        final = {'candidates': [{'content': {'role': 'model', 'parts': [{'text': ''}]}, 'finishReason': 'STOP'}], 'usageMetadata': {'promptTokenCount': 3, 'candidatesTokenCount': self.chunks}}

        yield 'data: ' + json.dumps(final) + '\r\n\r\n', False


@contextmanager
def slow_provider(chunks: int = 12, delay: float = 0.08, done: bool = True, reasoning: bool = False) -> Iterator[SlowProvider]:
    """
    Run a slow provider on a free loopback port for the block.
    """

    provider = SlowProvider(chunks=chunks, delay=delay, done=done, reasoning=reasoning)
    ready = threading.Event()
    loop = asyncio.new_event_loop()
    runner: Optional[web.AppRunner] = None

    async def start() -> None:
        nonlocal runner

        app = web.Application()
        app.router.add_get('/{tail:.*}', provider.models)
        app.router.add_post('/{tail:.*}', provider.answer)

        runner = web.AppRunner(app)
        await runner.setup()

        site = web.TCPSite(runner, '127.0.0.1', 0)
        await site.start()

        provider.port = site._server.sockets[0].getsockname()[1]
        ready.set()

    def serve() -> None:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(start())
        loop.run_forever()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    ready.wait(5)

    try:
        yield provider

    finally:
        asyncio.run_coroutine_threadsafe(runner.cleanup(), loop).result(5)
        loop.call_soon_threadsafe(loop.stop)
        thread.join(5)
