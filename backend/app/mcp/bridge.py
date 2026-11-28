"""
stdio bridge to the backend's MCP endpoint.

Some MCP clients can only launch a local command and talk to it over
stdin/stdout. The bridge is that command: it connects to the MCP endpoint of
the running backend and relays tool listings and tool calls unchanged, so
the agent still works on the live workstation. It holds no state and
implements no tools of its own; when the backend is not running it exits
with an error instead of offering a disconnected copy.

The endpoint requires a personal access token: the bridge sends
`$PHANTOM_MCP_TOKEN` as `Authorization: Bearer`, and never logs it. The
endpoint is `$PHANTOM_MCP_URL`, else `$PHANTOM_URL/mcp` (one base URL
serves the bridge and the channel, `app.mcp.channel`).
"""

import os

from typing import Dict, Optional

from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.shared._httpx_utils import create_mcp_http_client
from mcp.types import CallToolRequestParams, CallToolResult, ListToolsResult, PaginatedRequestParams


DEFAULT_URL = 'http://127.0.0.1:8000/mcp'

URL_VARIABLE = 'PHANTOM_MCP_URL'

BASE_VARIABLE = 'PHANTOM_URL'

TOKEN_VARIABLE = 'PHANTOM_MCP_TOKEN'


def endpoint_url(argument: Optional[str] = None) -> str:
    """
    Resolve the backend MCP endpoint.

    Args:
        argument: URL given on the command line, if any.

    Returns:
        The argument, else $PHANTOM_MCP_URL, else $PHANTOM_URL/mcp, else
        the local default.
    """

    base = (os.environ.get(BASE_VARIABLE) or '').strip().rstrip('/')

    return argument or os.environ.get(URL_VARIABLE) or (f'{base}/mcp' if base else DEFAULT_URL)


def auth_headers(token: Optional[str] = None) -> Dict[str, str]:
    """
    The Authorization header for the bridge's token.

    Args:
        token: Token, else $PHANTOM_MCP_TOKEN.

    Returns:
        The header, or nothing when no token is configured.
    """

    value = (token or os.environ.get(TOKEN_VARIABLE) or os.environ.get('PHANTOM_TOKEN') or '').strip()

    return {'Authorization': f'Bearer {value}'} if value else {}


async def serve(url: str, token: Optional[str] = None) -> None:
    """
    Relay MCP over stdio to a backend endpoint until stdin closes.

    Args:
        url: Streamable HTTP endpoint of the running backend.
        token: Personal access token, else $PHANTOM_MCP_TOKEN.
    """

    transport = streamable_http_client(url, http_client=create_mcp_http_client(headers=auth_headers(token)))

    async with Client(transport, cache=None) as client:
        info = client.server_info

        async def list_tools(_context, params: Optional[PaginatedRequestParams]) -> ListToolsResult:
            """
            Forward a tool listing.
            """

            return await client.list_tools(cursor=params.cursor if params is not None else None)

        async def call_tool(_context, params: CallToolRequestParams) -> CallToolResult:
            """
            Forward a tool call.
            """

            return await client.call_tool(params.name, params.arguments or {})

        server = Server(
            info.name if info is not None else 'phantom',
            version       = info.version if info is not None else '',
            instructions  = client.instructions,
            on_list_tools = list_tools,
            on_call_tool  = call_tool,
        )

        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())
