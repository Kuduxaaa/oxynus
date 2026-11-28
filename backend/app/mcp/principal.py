"""
Hands the authenticated principal to every MCP handler.

`app.api.agent_auth.McpAuthentication` authenticates the HTTP request and
stores the principal in the ASGI scope. The SDK runs handlers in tasks of
its own (stateless requests are served from the session manager's task
group), so a context variable set around the HTTP request is not relied
on. Instead this context-tier middleware, which wraps every inbound
JSON-RPC message in the task that runs its handler, reads the principal
from the request the transport attached to the message (`ctx.request`)
and sets it for exactly that handler. Concurrent requests with different
tokens therefore never share a principal.

The middleware also keeps the agent registry current (`initialize`
records what the client declared; later requests mark it connected) and
runs `subscriptions/listen` inside a cancel scope registered for the
token and agent, so revoking the token or disconnecting the agent ends
the stream with a `stream_closed` error.

Without an HTTP request (the in-process transport used by tests) the
principal already set in the caller's context is kept; without any
principal the toolkit refuses every call.
"""

from typing import Any, Optional

from mcp.server.context import CallNext, HandlerResult, ServerRequestContext
from mcp.shared.exceptions import MCPError
from mcp.types import INVALID_REQUEST

from app.core.agents.context import acting_as, current_principal
from app.core.agents.principal import Principal
from app.runtime.container import Container
from app.services.agents import AgentServices


SCOPE_KEY = 'phantom.principal'

LISTEN = 'subscriptions/listen'


def request_principal(ctx: ServerRequestContext[Any, Any]) -> Optional[Principal]:
    """
    The principal the HTTP layer attached to this message's request.
    """

    scope = getattr(ctx.request, 'scope', None)

    return scope.get(SCOPE_KEY) if isinstance(scope, dict) else None


def client_address(ctx: ServerRequestContext[Any, Any]) -> Optional[str]:
    """
    The client address of this message's HTTP request.
    """

    client = getattr(ctx.request, 'client', None)

    return getattr(client, 'host', None)


class PrincipalMiddleware:
    """
    Context-tier MCP middleware setting the principal per handler.

    Attributes:
        container: Runtime container (sessions, agent runtime).
    """

    def __init__(self, container: Container):
        self.container = container

    async def __call__(self, ctx: ServerRequestContext[Any, Any], call_next: CallNext) -> HandlerResult:
        """
        Run one handler for its principal.
        """

        principal = request_principal(ctx) or current_principal()

        if principal is None:
            return await call_next(ctx)

        if principal.token_id is not None and ctx.request_id is not None:
            principal = await self.identify(principal, ctx)

        with acting_as(principal):
            if ctx.method == LISTEN:
                return await self.listen(principal, ctx, call_next)

            return await call_next(ctx)

    async def identify(self, principal: Principal, ctx: ServerRequestContext[Any, Any]) -> Principal:
        """
        Attribute the request to its registry agent.
        """

        async with self.container.session_factory() as session:
            services = AgentServices(session, self.container.bus, self.container.agents)

            return await services.auth.identify(principal, ctx.method, ctx.params, client_address(ctx))

    async def listen(self, principal: Principal, ctx: ServerRequestContext[Any, Any], call_next: CallNext) -> HandlerResult:
        """
        Serve a listen stream that revocation or disconnection can end.

        Raises:
            MCPError: The stream was closed by the user.
        """

        with self.container.agents.streams.track(principal.token_id, principal.agent_id) as stream:
            with stream.scope:
                result = await call_next(ctx)

        if stream.scope.cancelled_caught:
            raise MCPError(INVALID_REQUEST, f'The stream was closed: {stream.reason}', {'code': 'stream_closed', 'reason': stream.reason})

        return result
