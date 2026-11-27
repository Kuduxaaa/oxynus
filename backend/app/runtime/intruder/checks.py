"""
Where an attack request may go.

Every request (and, with `follow_redirects`, every hop) is checked
before it is sent:

- the destination host must be in the vault scope, read again with
  every result write, so a narrowed scope applies while the attack runs;
- a Host header must name an in-scope host too, so a payload cannot
  move the request to another virtual host out of scope;
- for an attack an agent created or started, the workstation's own
  settings, retention, prune and MCP endpoints on a loopback address are
  refused, exactly like an agent's replay (`app.mcp.guards`); the path is
  also checked after resolving dot segments and percent-encoding, since
  a payload controls it.

A refused request is not sent; its result records why.
"""

import posixpath

from typing import Optional
from urllib.parse import unquote, urlsplit, urlunsplit

from app.core.exceptions import PermissionDeniedError
from app.core.intruder import OutgoingRequest
from app.core.scope import ScopePolicy
from app.mcp.guards import refuse_workstation_control


def normalized(url: str) -> str:
    """
    A URL with its path percent-decoded and its dot segments resolved.
    """

    parts = urlsplit(url)
    path = posixpath.normpath('/' + unquote(parts.path).lstrip('/'))

    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, ''))


class Destinations:
    """
    The destination checks of one run.

    Attributes:
        scope: Vault scope in effect.
    """

    def __init__(self, scope: ScopePolicy, agent: bool, api_prefix: str):
        self.scope = scope
        self._agent = agent
        self._api_prefix = api_prefix

    def update(self, scope: ScopePolicy) -> None:
        """
        Apply a re-read scope.
        """

        self.scope = scope

    def check(self, host: str, url: str) -> Optional[str]:
        """
        Why a destination is refused.

        Args:
            host: Destination host.
            url: Absolute URL.

        Returns:
            The reason, or None when it may be sent.
        """

        if not self.scope.allows(host):
            return f'Out of scope: {host} is not in the vault scope; the request was not sent'

        if not self._agent:
            return None

        try:
            refuse_workstation_control(url, self._api_prefix)
            refuse_workstation_control(normalized(url), self._api_prefix)

        except PermissionDeniedError as error:
            return f'{error.message}; the request was not sent'

        except ValueError:
            return 'The URL cannot be checked; the request was not sent'

        return None

    def request(self, request: OutgoingRequest) -> Optional[str]:
        """
        Why a request is refused, Host header included.
        """

        reason = self.check(request.host, request.url)

        if reason is None and request.host_header is not None and not self.scope.allows(request.host_header):
            return f'Out of scope: the Host header names {request.host_header}, which is not in the vault scope; the request was not sent'

        return reason

