"""
Configuration of the stdio server, read from its environment.

One base URL is enough: `PHANTOM_URL` (default `http://127.0.0.1:8000`,
the backend's own port) gives the MCP endpoint (`<base>/mcp`) and the
Bridge (`<base>/api/v1/bridge`). The older `PHANTOM_MCP_URL` and an
explicit `PHANTOM_BRIDGE_URL` still win when set. The token comes from
`PHANTOM_MCP_TOKEN` (or `PHANTOM_TOKEN`) and is never logged.
"""

import os

from dataclasses import dataclass
from typing import Mapping, Optional


DEFAULT_BASE = 'http://127.0.0.1:8000'

BASE_VARIABLE = 'PHANTOM_URL'

MCP_VARIABLE = 'PHANTOM_MCP_URL'

BRIDGE_VARIABLE = 'PHANTOM_BRIDGE_URL'

TOKEN_VARIABLES = ('PHANTOM_MCP_TOKEN', 'PHANTOM_TOKEN')

PERMISSIONS_VARIABLE = 'PHANTOM_CHANNEL_PERMISSIONS'

AGENT_VARIABLE = 'PHANTOM_AGENT_NAME'

MCP_PATH = '/mcp'

BRIDGE_PATH = '/api/v1/bridge'

TRUE_WORDS = ('1', 'true', 'yes', 'on')


def base_url(environ: Mapping[str, str]) -> str:
    """
    The backend origin, without a trailing slash.
    """

    return (environ.get(BASE_VARIABLE) or DEFAULT_BASE).strip().rstrip('/')


def mcp_url(environ: Mapping[str, str], argument: Optional[str] = None) -> str:
    """
    The MCP endpoint: the command-line URL, else `PHANTOM_MCP_URL`, else
    `<PHANTOM_URL>/mcp`.
    """

    return (argument or environ.get(MCP_VARIABLE) or f'{base_url(environ)}{MCP_PATH}').strip()


def bridge_url(environ: Mapping[str, str]) -> str:
    """
    The Bridge API root: `PHANTOM_BRIDGE_URL`, else `<PHANTOM_URL>/api/v1/bridge`.
    """

    return (environ.get(BRIDGE_VARIABLE) or f'{base_url(environ)}{BRIDGE_PATH}').strip().rstrip('/')


def token_of(environ: Mapping[str, str]) -> str:
    """
    The personal access token, or an empty string.
    """

    for name in TOKEN_VARIABLES:
        value = (environ.get(name) or '').strip()

        if value:
            return value

    return ''


def flag(environ: Mapping[str, str], name: str) -> bool:
    """
    Whether an opt-in variable is set to a true word.
    """

    return (environ.get(name) or '').strip().lower() in TRUE_WORDS


@dataclass(frozen=True)
class ChannelConfig:
    """
    What the channel needs to reach Phantom.

    Attributes:
        mcp_url: Phantom's MCP endpoint (tools are relayed from it).
        bridge_url: Phantom's Bridge API root.
        token: Personal access token (bearer), never logged.
        client_name: Client name of the hello; with the token it selects
            the agent, so it matches Claude Code's own name.
        permissions: Relay Claude Code's tool permission prompts to
            Phantom (off unless `PHANTOM_CHANNEL_PERMISSIONS=1`).
        permission_seconds: How long a relayed prompt waits in Phantom.
        max_content: Longest message text pushed into the session.
        heartbeat_seconds: The Bridge heartbeat (a silent stream for
            three of them is reconnected).
    """

    mcp_url:            str
    bridge_url:         str
    token:              str
    client_name:        str = 'claude-code'
    permissions:        bool = False
    permission_seconds: int = 600
    max_content:        int = 20_000
    heartbeat_seconds:  float = 15.0

    @classmethod
    def from_env(cls, environ: Optional[Mapping[str, str]] = None, argument: Optional[str] = None) -> 'ChannelConfig':
        """
        Read the configuration.

        Args:
            environ: Environment, else the process environment.
            argument: MCP URL given on the command line, if any.

        Returns:
            The configuration.
        """

        environ = os.environ if environ is None else environ

        return cls(
            mcp_url     = mcp_url(environ, argument),
            bridge_url  = bridge_url(environ),
            token       = token_of(environ),
            client_name = (environ.get(AGENT_VARIABLE) or 'claude-code').strip()[:64] or 'claude-code',
            permissions = flag(environ, PERMISSIONS_VARIABLE),
        )
