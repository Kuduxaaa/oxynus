"""
The MCP server switch (`mcp.enabled`).

The user turns every agent connection on or off in Settings >
Connections. Off, the MCP endpoints and the Bridge refuse every agent
request with `503 mcp_disabled` (before the token is looked at, so an
agent never mistakes it for a credential problem) and open agent streams
close. The interface itself keeps working. Only the user can change it.
"""

from typing import Any, Optional

from app.core.exceptions import ServiceUnavailableError


MCP_SETTING = 'mcp.enabled'

MCP_DEFAULT = True

DISABLED_CODE = 'mcp_disabled'

DISABLED_MESSAGE = 'Phantom MCP is turned off in Settings > Connections. The user can turn it back on there; agents cannot.'

DISABLED_REASON = 'mcp_disabled'


class McpDisabledError(ServiceUnavailableError):
    """
    Raised when an agent calls Phantom while the user turned MCP off.
    """

    code = DISABLED_CODE

    def __init__(self, message: str = DISABLED_MESSAGE, details: Optional[Any] = None):
        super().__init__(message, details if details is not None else {'setting': MCP_SETTING})


def stored_enabled(value: Any) -> bool:
    """
    Read a stored switch value; anything but a boolean reads as the
    default (on), so a damaged value never locks the user out silently.

    Args:
        value: Stored JSON value, or None when never saved.

    Returns:
        Whether MCP is on.
    """

    return value if isinstance(value, bool) else MCP_DEFAULT
