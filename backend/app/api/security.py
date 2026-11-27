"""
Request origin guard.

The API has no authentication yet and listens on loopback, so the threat is a
web page in the user's browser sending requests to it. CORS stops such a page
from reading responses, but "simple" requests (a POST with no body, or a form
post) are still delivered. This middleware rejects every state-changing
request that a browser marks as coming from another origin.
"""

from typing import Iterable

from starlette.types import ASGIApp, Receive, Scope, Send

from fastapi.responses import JSONResponse

from app.api.errors import error_body


SAFE_METHODS = frozenset({'GET', 'HEAD', 'OPTIONS'})


class OriginGuardMiddleware:
    """
    ASGI middleware refusing cross-origin state-changing requests.

    A request is refused when it uses an unsafe method and either carries an
    Origin header that is not allowed, or is marked `Sec-Fetch-Site:
    cross-site` by the browser. Non-browser clients send neither header and
    are unaffected.
    """

    def __init__(self, app: ASGIApp, allowed_origins: Iterable[str]):
        self.app = app
        self.allowed = frozenset(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """
        Inspect HTTP requests and pass everything else through.

        Args:
            scope: ASGI connection scope.
            receive: ASGI receive callable.
            send: ASGI send callable.
        """

        if scope['type'] != 'http' or scope['method'] in SAFE_METHODS:
            await self.app(scope, receive, send)
            return

        headers = {key.decode('latin-1'): value.decode('latin-1') for key, value in scope['headers']}
        origin = headers.get('origin')
        fetch_site = headers.get('sec-fetch-site')

        foreign_origin = origin is not None and origin not in self.allowed
        cross_site = fetch_site == 'cross-site'

        if not foreign_origin and not cross_site:
            await self.app(scope, receive, send)
            return

        response = JSONResponse(
            status_code = 403,
            content     = error_body('forbidden_origin', 'Requests from other websites are not accepted'),
        )

        await response(scope, receive, send)
