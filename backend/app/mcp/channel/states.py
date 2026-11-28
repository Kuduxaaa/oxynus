"""
Connection states of the channel, and what the session is told.

A state change is logged on stderr. The session hears about it only when
the user must act (MCP turned off, the token refused) and when the
connection comes back after that, once per change, as a channel event
from `phantom` itself rather than from the user.
"""

from enum import Enum
from typing import Optional

from app.mcp.channel.outbox import Outbox, log
from app.mcp.channel.text import status_params


class State(str, Enum):
    """
    Where the channel stands.
    """

    STARTING     = 'starting'
    CONNECTED    = 'connected'
    DISABLED     = 'disabled'
    UNAUTHORIZED = 'unauthorized'
    FORBIDDEN    = 'forbidden'
    OFFLINE      = 'offline'


TOLD = {
    State.DISABLED:     'Phantom MCP is turned off in Settings > Connections. Messages from Phantom and Phantom tools are paused until the user turns it back on there.',
    State.UNAUTHORIZED: 'Phantom refused this connection\'s token (revoked, rotated or expired). The user can create a new token in Settings > Connections and run the registration command again.',
    State.FORBIDDEN:    'Phantom\'s token for this connection lacks the bridge grants (bridge.read and bridge.create). The user can change the token in Settings > Connections.',
}

BACK = 'Phantom is reachable again: messages from the Agent page arrive here as before.'


def state_of(code: str, status: int) -> State:
    """
    The state a refusal puts the channel in.
    """

    if code == 'mcp_disabled':
        return State.DISABLED

    if status == 401 or code in ('token_revoked', 'token_rotated', 'token_expired', 'invalid_token', 'authorization_changed'):
        return State.UNAUTHORIZED

    if status == 403:
        return State.FORBIDDEN

    return State.OFFLINE


class ChannelState:
    """
    The current state.

    Attributes:
        outbox: Writer to Claude Code.
        current: The state now.
    """

    def __init__(self, outbox: Outbox):
        self.outbox = outbox
        self.current = State.STARTING

    async def enter(self, state: State, detail: Optional[str] = None) -> None:
        """
        Move to a state; log and tell the session when it changed.
        """

        if state == self.current:
            return

        previous, self.current = self.current, state

        log(f'{state.value}' + (f' ({detail})' if detail else ''))

        if state in TOLD:
            await self.outbox.channel(status_params(TOLD[state], state.value))

        elif state == State.CONNECTED and previous in TOLD:
            await self.outbox.channel(status_params(BACK, state.value))
