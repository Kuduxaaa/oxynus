"""
The channel's Bridge connection (`docs/agents/bridge-protocol.md`).

Async httpx, one client per process. Every request carries the token as
`Authorization: Bearer` and, after hello, `X-Phantom-Agent`. A refused
request raises `BridgeRefused` with Phantom's error code (`mcp_disabled`,
`token_revoked`, ...), never with the request or the token in it.
"""

import json

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, List, Optional

import httpx

from app.mcp.channel.config import ChannelConfig
from app.mcp.channel.events import BridgeEvent, parse_stream


PROTOCOL = '1'

VERSION = '1.0'

CAPABILITIES = ('messages', 'approvals', 'polling')


class BridgeRefused(Exception):
    """
    Phantom refused a Bridge request.

    Attributes:
        status: HTTP status.
        code: Phantom's error code.
    """

    def __init__(self, status: int, code: str, message: str):
        super().__init__(f'{status} {code}: {message}')

        self.status = status
        self.code = code
        self.message = message


def refused(response: httpx.Response, body: bytes) -> BridgeRefused:
    """
    The error of a refused response.
    """

    try:
        error = json.loads(body or b'{}').get('error') or {}

    except (ValueError, AttributeError):
        error = {}

    error = error if isinstance(error, dict) else {}

    return BridgeRefused(response.status_code, str(error.get('code') or 'error'), str(error.get('message') or f'HTTP {response.status_code}'))


class BridgeClient:
    """
    Bridge requests of the channel.

    Attributes:
        config: Channel configuration.
        http: The httpx client.
        agent_id: Public agent id from hello.
    """

    def __init__(self, config: ChannelConfig, http: Optional[httpx.AsyncClient] = None):
        self.config = config
        self.http = http or httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0))
        self.agent_id: Optional[str] = None

    @property
    def headers(self) -> Dict[str, str]:
        """
        Headers of every request.
        """

        headers = {'Authorization': f'Bearer {self.config.token}'}

        if self.agent_id:
            headers['X-Phantom-Agent'] = self.agent_id

        return headers

    async def call(self, method: str, path: str, headers: Optional[Dict[str, str]] = None, **kwargs: Any) -> Any:
        """
        One request; the decoded answer.

        Raises:
            BridgeRefused: Phantom answered with an error.
            httpx.HTTPError: Phantom could not be reached.
        """

        response = await self.http.request(method, f'{self.config.bridge_url}{path}', headers={**self.headers, **(headers or {})}, **kwargs)

        if response.status_code >= 400:
            raise refused(response, response.content)

        return response.json()

    async def hello(self) -> Dict[str, Any]:
        """
        Say hello (protocol 1) and learn the agent id.
        """

        self.agent_id = None

        answer = await self.call('POST', '/hello', json={
            'protocol':     PROTOCOL,
            'client':       {'name': self.config.client_name, 'version': VERSION},
            'capabilities': list(CAPABILITIES),
        })

        self.agent_id = answer['agent_id']

        return answer

    async def send(self, conversation_id: int, text: str, key: str) -> Dict[str, Any]:
        """
        Post an agent message; the key makes a retried send safe.
        """

        return await self.call('POST', f'/conversations/{conversation_id}/messages', headers={'Idempotency-Key': key}, json={'type': 'text', 'content': text})

    async def ack(self, message_ids: List[int]) -> Dict[str, Any]:
        """
        Acknowledge messages pushed into the session.
        """

        return await self.call('POST', '/messages/ack', json={'message_ids': message_ids})

    async def conversation(self, conversation_id: int) -> Dict[str, Any]:
        """
        One conversation of this agent.
        """

        return await self.call('GET', f'/conversations/{conversation_id}')

    async def messages(self, conversation_id: int, after_seq: int, limit: int) -> Dict[str, Any]:
        """
        Messages after a sequence number, in order.
        """

        return await self.call('GET', f'/conversations/{conversation_id}/messages', params={'after_seq': after_seq, 'limit': limit})

    async def request_approval(self, conversation_id: int, operation: str, reason: str, expires_in: int) -> Dict[str, Any]:
        """
        Ask the user to decide in the conversation.
        """

        return await self.call('POST', '/approvals', json={
            'conversation_id': conversation_id,
            'operation':       operation,
            'reason':          reason,
            'expires_in':      expires_in,
        })

    async def poll(self, cursor: int, wait: float) -> Dict[str, Any]:
        """
        Stored events after the cursor, waiting up to `wait` seconds.
        """

        return await self.call('GET', '/events/poll', params={'after': cursor, 'wait': wait}, timeout=httpx.Timeout(wait + 15.0, connect=5.0))

    @asynccontextmanager
    async def stream(self, cursor: int) -> AsyncIterator[AsyncIterator[BridgeEvent]]:
        """
        The event stream after the cursor (`Last-Event-ID`).

        Yields:
            The events as they arrive.

        Raises:
            BridgeRefused: Phantom refused the stream.
        """

        headers = {'Accept': 'text/event-stream', 'Last-Event-ID': str(cursor)}
        timeout = httpx.Timeout(10.0, read=self.config.heartbeat_seconds * 3)

        async with self.http.stream('GET', f'{self.config.bridge_url}/events', headers={**self.headers, **headers}, timeout=timeout) as response:
            if response.status_code >= 400:
                raise refused(response, await response.aread())

            yield parse_stream(response.aiter_lines())

    async def aclose(self) -> None:
        """
        Close the connection pool.
        """

        await self.http.aclose()
