#!/usr/bin/env python3
"""
Phantom MCP over stdio, and Phantom's channel for Claude Code.

The MCP server runs inside the backend and is served at
http://127.0.0.1:8000/mcp; connect HTTP-capable clients there directly.
This command is for clients that launch a local process instead. Nobody
runs it by hand: Settings > Connections > Connect Claude Code generates
the one command that registers it in Claude Code, with this machine's
interpreter, path, address and token filled in.

    mcp_server.py --channel     live channel: pushes the messages you write
                                in Phantom's Agent page into a running
                                Claude Code session, replies come back
                                with phantom_reply, and every Phantom
                                tool is relayed (docs/agents/claude-code.md)
    mcp_server.py [URL]         plain bridge: relays Phantom's tools only

Environment (set by the registration command): PHANTOM_URL (the backend,
default http://127.0.0.1:8000), PHANTOM_MCP_TOKEN (a token from Settings >
Connections), optionally PHANTOM_CHANNEL_PERMISSIONS=1 (relay Claude
Code's tool permission prompts to Phantom). PHANTOM_MCP_URL and
PHANTOM_BRIDGE_URL still override the derived endpoints.
"""

import sys

import anyio

from app.mcp.bridge import endpoint_url, serve
from app.mcp.channel import ChannelConfig, run_stdio


CHANNEL_FLAG = '--channel'


def root_cause(error: BaseException) -> BaseException:
    """
    First underlying error of a (nested) exception group.

    Args:
        error: Raised error.

    Returns:
        The innermost first error.
    """

    while isinstance(error, BaseExceptionGroup) and error.exceptions:
        error = error.exceptions[0]

    return error


def channel(arguments: list) -> None:
    """
    Run the channel until Claude Code closes stdin.

    Args:
        arguments: Command-line arguments after the flag is removed.
    """

    config = ChannelConfig.from_env(argument=arguments[0] if arguments else None)

    try:
        anyio.run(run_stdio, config)

    except Exception as error:
        print(f'Phantom channel stopped: {type(root_cause(error)).__name__}: {root_cause(error)}', file=sys.stderr)

        sys.exit(1)


def bridge(arguments: list) -> None:
    """
    Run the plain bridge against the URL from the command line or environment.

    Args:
        arguments: Command-line arguments.
    """

    url = endpoint_url(arguments[0] if arguments else None)

    try:
        anyio.run(serve, url)

    except Exception as error:
        print(f'Phantom MCP bridge: cannot use {url} ({type(root_cause(error)).__name__}: {root_cause(error)}). Is the backend running, MCP turned on in Settings > Connections, and PHANTOM_MCP_TOKEN set to a valid token?', file=sys.stderr)

        sys.exit(1)


def main() -> None:
    """
    Pick the mode from the command line.
    """

    arguments = sys.argv[1:]

    if CHANNEL_FLAG in arguments:
        channel([argument for argument in arguments if argument != CHANNEL_FLAG])

    else:
        bridge(arguments)


if __name__ == '__main__':
    main()
