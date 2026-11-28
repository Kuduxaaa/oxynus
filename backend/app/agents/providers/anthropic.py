"""
Anthropic Messages API.

Streaming: `POST {base}/v1/messages` with `stream: true`. Events:
`message_start` (input usage), `content_block_start` (a `text` or
`tool_use` block with its id and name), `content_block_delta`
(`text_delta`, `thinking_delta` reasoning when the model thinks, or
`input_json_delta` fragments of a tool's input),
`content_block_stop`, `message_delta` (stop reason, output usage),
`message_stop`, `error`. Models: `GET {base}/v1/models`.
"""

import json

from typing import Any, AsyncIterator, Dict, List

from app.agents.providers.base import Adapter, parsed_arguments
from app.agents.providers.types import (
    ChatMessage,
    ChatRequest,
    DoneEvent,
    ErrorEvent,
    ModelInfo,
    ReasoningDelta,
    StreamEvent,
    TextDelta,
    ToolCall,
    ToolCallEvent,
    UsageEvent,
)


VERSION = '2023-06-01'

ERROR_TYPES = {
    'authentication_error': 'auth',
    'permission_error':     'auth',
    'rate_limit_error':     'rate_limit',
    'overloaded_error':     'unavailable',
    'api_error':            'unavailable',
    'not_found_error':      'invalid_model',
}


def wire_messages(messages: List[ChatMessage]) -> List[Dict[str, Any]]:
    """
    Messages in the Messages API format: tool results are `user`
    messages with `tool_result` blocks, consecutive ones merged.
    """

    wired: List[Dict[str, Any]] = []

    for message in messages:
        if message.role == 'tool':
            block = {'type': 'tool_result', 'tool_use_id': message.tool_call_id, 'content': message.text}

            if wired and wired[-1]['role'] == 'user' and isinstance(wired[-1]['content'], list) and wired[-1]['content'][0].get('type') == 'tool_result':
                wired[-1]['content'].append(block)
            else:
                wired.append({'role': 'user', 'content': [block]})

            continue

        if message.role == 'assistant' and message.tool_calls:
            blocks: List[Dict[str, Any]] = [{'type': 'text', 'text': message.text}] if message.text else []
            blocks += [{'type': 'tool_use', 'id': call.id, 'name': call.name, 'input': call.arguments} for call in message.tool_calls]
            wired.append({'role': 'assistant', 'content': blocks})

            continue

        wired.append({'role': message.role, 'content': message.text or ' '})

    return wired


def request_body(request: ChatRequest) -> Dict[str, Any]:
    """
    The Messages API request body.
    """

    body: Dict[str, Any] = {
        'model':      request.model,
        'stream':     True,
        'max_tokens': request.max_tokens,
        'system':     request.system,
        'messages':   wire_messages(list(request.messages)),
    }

    if request.tools:
        body['tools'] = [{'name': tool.name, 'description': tool.description, 'input_schema': tool.parameters} for tool in request.tools]

    return body


class EventReader:
    """
    Turns Messages API events into internal events.
    """

    def __init__(self) -> None:
        self.blocks: Dict[int, Dict[str, str]] = {}
        self.input_tokens = 0
        self.output_tokens = 0
        self.reason = 'stop'

    def read(self, name: str, data: Dict[str, Any]) -> List[StreamEvent]:
        """
        Events of one server event.
        """

        kind = data.get('type') or name

        if kind == 'message_start':
            usage = (data.get('message') or {}).get('usage') or {}
            self.input_tokens = int(usage.get('input_tokens') or 0)

        elif kind == 'content_block_start':
            block = data.get('content_block') or {}

            if block.get('type') == 'tool_use':
                self.blocks[int(data.get('index', 0))] = {'id': str(block.get('id') or ''), 'name': str(block.get('name') or ''), 'json': ''}

        elif kind == 'content_block_delta':
            delta = data.get('delta') or {}

            if delta.get('type') == 'text_delta' and delta.get('text'):
                return [TextDelta(str(delta['text']))]

            if delta.get('type') == 'thinking_delta' and delta.get('thinking'):
                return [ReasoningDelta(str(delta['thinking']))]

            if delta.get('type') == 'input_json_delta':
                self.blocks.setdefault(int(data.get('index', 0)), {'id': '', 'name': '', 'json': ''})['json'] += delta.get('partial_json') or ''

        elif kind == 'content_block_stop':
            block = self.blocks.pop(int(data.get('index', 0)), None)

            if block is not None and block['name']:
                return [ToolCallEvent(ToolCall(block['id'] or f'toolu_{data.get("index", 0)}', block['name'], parsed_arguments(block['json'] or '{}')))]

        elif kind == 'message_delta':
            self.reason = str((data.get('delta') or {}).get('stop_reason') or self.reason)
            self.output_tokens = int((data.get('usage') or {}).get('output_tokens') or self.output_tokens)

        elif kind == 'error':
            error = data.get('error') or {}

            return [ErrorEvent(ERROR_TYPES.get(str(error.get('type')), 'unavailable'), str(error.get('message') or 'The provider failed'))]

        return []

    def finish(self) -> List[StreamEvent]:
        """
        Usage and the end.
        """

        reason = 'tool_calls' if self.reason == 'tool_use' else ('length' if self.reason == 'max_tokens' else self.reason)

        return [UsageEvent(self.input_tokens, self.output_tokens), DoneEvent(reason)]


class AnthropicAdapter(Adapter):
    """
    Messages API adapter.
    """

    def headers(self) -> Dict[str, str]:
        """
        `x-api-key` and the API version.
        """

        return {'x-api-key': self.config.api_key or '', 'anthropic-version': VERSION, 'Accept': 'text/event-stream, application/json'}

    async def list_models(self) -> List[ModelInfo]:
        """
        `GET /v1/models`.
        """

        data = await self.get_json('v1/models', {'limit': '100'})

        return [
            ModelInfo(id=str(row['id']), label=str(row.get('display_name') or row['id']))
            for row in (data.get('data') if isinstance(data, dict) else None) or []
            if isinstance(row, dict) and row.get('id')
        ]

    async def events(self, request: ChatRequest) -> AsyncIterator[StreamEvent]:
        """
        Stream one answer.
        """

        reader = EventReader()

        async for name, data in self.post_events('v1/messages', request_body(request)):
            if name == 'phantom.error':
                yield self.phantom_error(data)

                return

            try:
                payload = json.loads(data)

            except ValueError:
                continue

            for event in reader.read(name or '', payload):
                yield event

                if isinstance(event, ErrorEvent):
                    return

        for event in reader.finish():
            yield event
