"""
Google Gemini (Generative Language API).

Streaming: `POST {base}/models/{model}:streamGenerateContent?alt=sse`
with the key in `x-goog-api-key`. Each `data:` chunk is a
`GenerateContentResponse`: `candidates[0].content.parts` hold `text` or a
`functionCall {name, args}` (complete, not fragmented); a text part marked
`thought: true` is reasoning, not answer; `finishReason`
ends it, `usageMetadata` carries the token counts. Gemini gives calls no
ids, so Phantom numbers them. Models: `GET {base}/models`.
"""

import json

from typing import Any, AsyncIterator, Dict, List

from app.agents.providers.base import Adapter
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


SCHEMA_KEYS = ('type', 'description', 'properties', 'required', 'items', 'enum', 'format', 'nullable', 'minimum', 'maximum')


def schema_for(value: Any) -> Any:
    """
    A JSON Schema reduced to the subset Gemini accepts (no `$defs`,
    `anyOf` collapsed to its first non-null branch, no titles).
    """

    if not isinstance(value, dict):
        return value

    if 'anyOf' in value:
        options = [option for option in value['anyOf'] if isinstance(option, dict) and option.get('type') != 'null']

        return schema_for({**(options[0] if options else {'type': 'string'}), 'description': value.get('description', '')})

    shaped = {key: value[key] for key in SCHEMA_KEYS if key in value}

    if 'properties' in shaped:
        shaped['properties'] = {name: schema_for(item) for name, item in shaped['properties'].items()}

    if 'items' in shaped:
        shaped['items'] = schema_for(shaped['items'])

    if not shaped.get('description'):
        shaped.pop('description', None)

    return shaped or {'type': 'string'}


def wire_contents(messages: List[ChatMessage]) -> List[Dict[str, Any]]:
    """
    Messages as Gemini `contents` (roles `user` and `model`).
    """

    contents: List[Dict[str, Any]] = []

    for message in messages:
        if message.role == 'tool':
            part = {'functionResponse': {'name': message.name or 'tool', 'response': {'result': message.text}}}

            if contents and contents[-1]['role'] == 'user' and 'functionResponse' in contents[-1]['parts'][0]:
                contents[-1]['parts'].append(part)
            else:
                contents.append({'role': 'user', 'parts': [part]})

            continue

        parts: List[Dict[str, Any]] = [{'text': message.text}] if message.text else []
        parts += [{'functionCall': {'name': call.name, 'args': call.arguments}} for call in message.tool_calls]

        contents.append({'role': 'model' if message.role == 'assistant' else 'user', 'parts': parts or [{'text': ' '}]})

    return contents


def request_body(request: ChatRequest) -> Dict[str, Any]:
    """
    The `streamGenerateContent` request body.
    """

    body: Dict[str, Any] = {
        'systemInstruction': {'parts': [{'text': request.system}]},
        'contents':          wire_contents(list(request.messages)),
        'generationConfig':  {'maxOutputTokens': request.max_tokens},
    }

    if request.tools:
        body['tools'] = [{'functionDeclarations': [
            {'name': tool.name, 'description': tool.description, 'parameters': schema_for(tool.parameters)}
            for tool in request.tools
        ]}]

    return body


class ChunkReader:
    """
    Turns Gemini chunks into internal events.
    """

    def __init__(self) -> None:
        self.count = 0
        self.reason = 'stop'
        self.usage = UsageEvent()

    def read(self, chunk: Dict[str, Any]) -> List[StreamEvent]:
        """
        Events of one chunk.
        """

        if isinstance(chunk.get('error'), dict):
            return [ErrorEvent('unavailable', str(chunk['error'].get('message') or 'The provider failed'))]

        events: List[StreamEvent] = []

        for candidate in chunk.get('candidates') or []:
            for part in (candidate.get('content') or {}).get('parts') or []:
                if part.get('text'):
                    kind = ReasoningDelta if part.get('thought') is True else TextDelta
                    events.append(kind(str(part['text'])))

                if isinstance(part.get('functionCall'), dict):
                    call = part['functionCall']
                    self.count += 1
                    events.append(ToolCallEvent(ToolCall(f'gemini_{self.count}', str(call.get('name') or ''), dict(call.get('args') or {}))))

            if candidate.get('finishReason'):
                self.reason = str(candidate['finishReason']).lower()

        usage = chunk.get('usageMetadata')

        if isinstance(usage, dict):
            self.usage = UsageEvent(int(usage.get('promptTokenCount') or 0), int(usage.get('candidatesTokenCount') or 0))

        return events

    def finish(self) -> List[StreamEvent]:
        """
        Usage and the end.
        """

        reason = 'tool_calls' if self.count else ('length' if self.reason == 'max_tokens' else 'stop')

        return [self.usage, DoneEvent(reason)]


class GeminiAdapter(Adapter):
    """
    Gemini adapter.
    """

    def headers(self) -> Dict[str, str]:
        """
        The key header (never a query parameter, which could be logged).
        """

        return {'x-goog-api-key': self.config.api_key or '', 'Accept': 'text/event-stream, application/json'}

    async def list_models(self) -> List[ModelInfo]:
        """
        `GET /models`, only models that generate content.
        """

        data = await self.get_json('models', {'pageSize': '200'})

        return [
            ModelInfo(id=str(row['name']).removeprefix('models/'), label=str(row.get('displayName') or row['name']), context_limit=row.get('inputTokenLimit'))
            for row in (data.get('models') if isinstance(data, dict) else None) or []
            if isinstance(row, dict) and row.get('name') and 'generateContent' in (row.get('supportedGenerationMethods') or ['generateContent'])
        ]

    async def events(self, request: ChatRequest) -> AsyncIterator[StreamEvent]:
        """
        Stream one answer.
        """

        reader = ChunkReader()
        path = f'models/{request.model}:streamGenerateContent'

        async for name, data in self.post_events(path, request_body(request), {'alt': 'sse'}):
            if name == 'phantom.error':
                yield self.phantom_error(data)

                return

            try:
                chunk = json.loads(data)

            except ValueError:
                continue

            for event in reader.read(chunk):
                yield event

                if isinstance(event, ErrorEvent):
                    return

        for event in reader.finish():
            yield event
