"""
Scope-enforcing HTTP client for engines.

Every request an engine makes goes through this client. Requests to hosts
outside the vault scope are refused before any packet is sent, so a crawler
following an external link or a template with an absolute URL can never
touch an out-of-scope system.

Redirects are never followed by the underlying transport. When a scan asks
for redirects, this client follows them itself and checks every hop against
the scope, so an in-scope host cannot bounce a request to an internal or
third-party address.
"""

from typing import Any, Dict, Optional, Set
from urllib.parse import urljoin

from app.core.scanners.http_client import HTTPClient
from app.core.scope import ScopePolicy, extract_host


REDIRECT_STATUSES = {301, 302, 303, 307, 308}
MAX_REDIRECTS = 10


def _header(headers: Dict[str, str], name: str) -> Optional[str]:
    """
    Case-insensitive header lookup.

    Args:
        headers: Response headers.
        name: Lower-case header name.

    Returns:
        Header value or None.
    """

    for key, value in headers.items():
        if key.lower() == name:
            return value

    return None


class ScopedHTTPClient(HTTPClient):
    """
    HTTPClient that blocks out-of-scope hosts, including on redirects.

    Attributes:
        policy: Scope policy of the vault being scanned.
        blocked_hosts: Hosts that were refused during this scan.
        follow: Whether redirects should be followed (scope-checked).
    """

    def __init__(self, policy: ScopePolicy, follow_redirects: bool = False, **kwargs: Any):
        super().__init__(follow_redirects=False, **kwargs)

        self.policy = policy
        self.follow = follow_redirects
        self.blocked_hosts: Set[str] = set()

    def _blocked(self, url: str) -> Dict[str, Any]:
        """
        Record a refused host and build the empty response engines expect.

        Args:
            url: Refused URL.

        Returns:
            Response dictionary explaining the refusal.
        """

        self.blocked_hosts.add(extract_host(url))

        return {
            'url':         url,
            'status_code': 0,
            'headers':     {},
            'body':        '',
            'raw':         '',
            'error':       'blocked: host is outside the vault scope',
            'blocked':     True,
        }

    async def request(
        self,
        method:  str,
        url:     str,
        headers: Optional[Dict[str, str]] = None,
        body:    Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send a request if its host is in scope, following redirects safely.

        Args:
            method: HTTP method.
            url: Absolute URL.
            headers: Extra request headers.
            body: Request body.

        Returns:
            Response dictionary. Refused hosts produce an empty response with
            `error` set; a redirect to an out-of-scope host returns the
            redirect response itself without following it.
        """

        if not self.policy.allows(url):
            return self._blocked(url)

        response = await super().request(method, url, headers=headers, body=body)

        for _ in range(MAX_REDIRECTS):
            if not self.follow or response.get('status_code') not in REDIRECT_STATUSES:
                return response

            location = _header(response.get('headers', {}), 'location')

            if not location:
                return response

            target = urljoin(response.get('url') or url, location)

            if not self.policy.allows(target):
                self.blocked_hosts.add(extract_host(target))

                return response

            if response['status_code'] == 303 or (response['status_code'] in (301, 302) and method.upper() == 'POST'):
                method, body = 'GET', None

            response = await super().request(method, target, headers=headers, body=body)

        return response
