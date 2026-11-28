"""
Long-lived agent state of a running workstation: the token pepper, the
authentication mode and the open listen streams of each token and agent.

Revoking a token or disconnecting an agent closes its open
`subscriptions/listen` streams through `AgentStreams.close`; every other
MCP request is authenticated on its own (the endpoint is stateless), so
nothing else stays open to close.
"""

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Dict, Iterator, Optional

import anyio

from app.config import Settings
from app.core.agents.tokens import derive_pepper
from app.core.config_key import load_key


@dataclass
class OpenStream:
    """
    One open listen stream.

    Attributes:
        token_id: Token it authenticated with.
        agent_id: Agent it belongs to.
        scope: Cancel scope around its handler.
        reason: Why it was closed, once it is.
    """

    token_id: Optional[int]
    agent_id: Optional[int]
    scope:    anyio.CancelScope
    reason:   Optional[str] = None


@dataclass
class AgentStreams:
    """
    The open listen streams, closable per token or agent.
    """

    _open: Dict[int, OpenStream] = field(default_factory=dict)

    @contextmanager
    def track(self, token_id: Optional[int], agent_id: Optional[int]) -> Iterator[OpenStream]:
        """
        Register a stream for the duration of its handler.

        Yields:
            The open stream; run the handler inside `stream.scope`.
        """

        stream = OpenStream(token_id, agent_id, anyio.CancelScope())
        self._open[id(stream)] = stream

        try:
            yield stream

        finally:
            self._open.pop(id(stream), None)

    def close(self, token_id: Optional[int] = None, agent_id: Optional[int] = None, reason: str = 'closed') -> int:
        """
        Close the streams of a token or an agent.

        Returns:
            Number of streams closed.
        """

        closed = 0

        for stream in list(self._open.values()):
            if (token_id is not None and stream.token_id == token_id) or (agent_id is not None and stream.agent_id == agent_id):
                stream.reason = reason
                stream.scope.cancel()
                closed += 1

        return closed

    def count(self) -> int:
        """
        Number of open streams.
        """

        return len(self._open)

    def count_of(self, agent_id: int) -> int:
        """
        Number of open streams of one agent.
        """

        return sum(1 for stream in self._open.values() if stream.agent_id == agent_id)


class AgentRuntime:
    """
    Agent state shared by the REST API and the MCP server.

    Attributes:
        settings: Application settings.
        streams: Open listen streams.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.streams = AgentStreams()
        self._pepper: Optional[bytes] = None

    @property
    def dev_mode(self) -> bool:
        """
        Whether MCP runs without tokens (`PHANTOM_MCP_AUTH=dev`).
        """

        return self.settings.MCP_AUTH == 'dev'

    def pepper(self) -> bytes:
        """
        The token HMAC key, derived once from the configuration key.

        Raises:
            ConfigKeyError: The configuration key is unusable.
        """

        if self._pepper is None:
            secret = self.settings.PHANTOM_CONFIG_KEY
            self._pepper = derive_pepper(load_key(secret.get_secret_value() if secret else None, self.settings.CONFIG_KEY_FILE))

        return self._pepper
