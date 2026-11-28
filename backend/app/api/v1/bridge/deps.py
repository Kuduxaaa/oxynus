"""
Who calls the Bridge API, and its services.

A request with `Authorization: Bearer phm_pat_…` is an agent: the token
is verified on every request (a revocation applies to the next one) and
the request is attributed to the agent named by `X-Phantom-Agent` (the
`agent_id` `hello` returned, which must belong to the token) or else to
the token's agent seen most recently. A request without `Authorization`
is the user of the interface, under the same trust boundary as the rest
of the loopback REST API (`docs/agents/authentication.md`). Identity is
never read from a request body. While the user has turned MCP off, every
agent request is refused with `503 mcp_disabled` before its token is
looked at; the user's own requests keep working.
"""

import dataclasses

from typing import Annotated, Optional

from fastapi import Depends, Request

from app.api.agent_auth import bearer, headers_of
from app.api.deps import ContainerDep, SessionDep
from app.core.agents.principal import Principal
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.services.agents import AGENT_EVENT, AgentServices
from app.services.bridge import BridgeServices


AGENT_HEADER = 'x-phantom-agent'


def address_of(request: Request) -> Optional[str]:
    """
    The client address of a request.
    """

    return request.client.host if request.client else None


async def bridge_principal(request: Request, container: ContainerDep) -> Optional[Principal]:
    """
    The principal of a Bridge request; None for the user.

    Raises:
        AuthenticationError: A malformed, unknown, expired or revoked
            token, or an `Authorization` header that is not Bearer.
        PermissionDeniedError: `X-Phantom-Agent` names an agent of
            another token.
        McpDisabledError: The user turned MCP off.
    """

    headers = headers_of(request.scope)

    if 'authorization' not in headers:
        return None

    async with container.session_factory() as session:
        await AgentServices(session, container.bus, container.agents).switch.require_enabled()

    credential = bearer(headers)

    if credential is None:
        raise AuthenticationError('The Bridge accepts Authorization: Bearer phm_pat_… only', code='invalid_token')

    async with container.session_factory() as session:
        services = AgentServices(session, container.bus, container.agents)
        principal = dataclasses.replace(await services.auth.authenticate(credential, address_of(request)), transport='bridge')
        named = headers.get(AGENT_HEADER)

        if named:
            agent = await services.auth.agents.by_public_id(named.strip())

            if agent is None or agent.token_id != principal.token_id:
                raise PermissionDeniedError('X-Phantom-Agent names an agent of another token', details={'reason': 'agent_identity'})

            principal = principal.with_agent(agent.id)

        if principal.agent_id is not None and not request.url.path.endswith('/bridge/hello'):
            await touched(services, principal, address_of(request))

    return principal


async def touched(services: AgentServices, principal: Principal, address: Optional[str]) -> None:
    """
    Record the agent's activity (connected, last seen).
    """

    token = await services.auth.tokens.get(principal.token_id)
    agent, changed = await services.auth.active(token, principal.agent_id, address)

    await services.auth.commit()

    if changed:
        await services.auth.announce(AGENT_EVENT, {'id': agent.public_id, 'action': agent.status})


def bridge_services(session: SessionDep, container: ContainerDep) -> BridgeServices:
    """
    The Bridge services of one request.
    """

    return container.bridge.services(session)


Caller = Annotated[Optional[Principal], Depends(bridge_principal)]

Bridge = Annotated[BridgeServices, Depends(bridge_services)]
