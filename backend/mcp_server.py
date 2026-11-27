#!/usr/bin/env python3
"""
Phantom MCP over stdio.

The MCP server runs inside the backend and is served at
http://127.0.0.1:8000/mcp; connect HTTP-capable clients there directly.
This command is a bridge for clients that can only launch a local process:
it relays stdio to the endpoint of the running backend.

Usage:
    python mcp_server.py                                   # http://127.0.0.1:8000/mcp
    python mcp_server.py http://127.0.0.1:3000/api/v1/mcp  # Docker
    PHANTOM_MCP_URL=... python mcp_server.py
"""

import sys

import anyio

from app.mcp.bridge import endpoint_url, serve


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


def main() -> None:
    """
    Run the bridge against the URL from the command line or environment.
    """

    url = endpoint_url(sys.argv[1] if len(sys.argv) > 1 else None)

    try:
        anyio.run(serve, url)

    except Exception as error:
        print(f'Phantom MCP bridge: cannot use {url} ({root_cause(error)!r}). Is the backend running?', file=sys.stderr)

        sys.exit(1)


if __name__ == '__main__':
    main()
