"""
Requests an agent may not send through the workstation.

Replay and intercept edits let an agent choose where a request goes. A
request to the workstation's own settings or MCP endpoints on a loopback
address could change the redaction policy from inside the agent's
session, so both tools refuse such destinations before anything is sent.
The retention policy, prune and flow delete (`/flows/delete`) endpoints
are refused for the same reason: deleting history stays a user decision
(`docs/guides/proxy/capture.md`).
"""

import ipaddress
import re

from urllib.parse import urlsplit

from app.core.exceptions import PermissionDeniedError


def is_loopback(host: str) -> bool:
    """
    Whether a host name or address refers to this machine.

    Args:
        host: Host from a URL, without brackets.

    Returns:
        True for localhost names and loopback or unspecified addresses.
    """

    name = host.strip('[]').lower().rstrip('.')

    if name == 'localhost' or name.endswith('.localhost'):
        return True

    try:
        address = ipaddress.ip_address(name)

    except ValueError:
        return False

    return address.is_loopback or address.is_unspecified


def refuse_workstation_control(url: str, api_prefix: str) -> None:
    """
    Refuse a request that would drive the workstation's own control plane.

    Args:
        url: Destination URL chosen by the agent.
        api_prefix: REST API prefix, e.g. `/api/v1`.

    Raises:
        PermissionDeniedError: The URL targets the settings, retention,
            prune, flow delete or MCP endpoints on a loopback address.
    """

    parts = urlsplit(url)
    path = parts.path or '/'

    protected = (f'{api_prefix}/settings', f'{api_prefix}/mcp', '/mcp', f'{api_prefix}/proxy/retention')
    prune = re.compile(rf'^{re.escape(api_prefix)}/vaults/[^/]+/flows/(prune|delete)/?$')

    guarded = any(path == prefix or path.startswith(f'{prefix}/') for prefix in protected) or prune.match(path)

    if is_loopback(parts.hostname or '') and guarded:
        raise PermissionDeniedError(
            "Agents cannot send requests to the workstation's settings, retention or MCP endpoints",
            details = {'url_path': path},
        )
