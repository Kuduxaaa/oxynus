"""
Workstation settings endpoints.

The redaction policies decide what agents and exports may see, and the
Intruder agent policy what attacks agents may run, so only the user may
change them. MCP tools have no way to write them, the
service refuses writes made on an agent's behalf, and this router refuses
requests that arrive with MCP transport headers or a bearer token (a
client that tunnels MCP traffic, or an agent replaying its own session
against the API). The MCP switch is user-only the same way.
"""

from fastapi import APIRouter, Request

from app.api.deps import AppSettings, Connections, ContainerDep, Intruder
from app.core.agents.launcher import launcher
from app.core.exceptions import PermissionDeniedError
from app.schemas.intruder import IntruderSettings
from app.schemas.mcp_switch import LauncherRead, McpSwitchRead, McpSwitchUpdate
from app.schemas.settings import RedactionSettings, RedactionSettingsUpdate


router = APIRouter(prefix='/settings', tags=['settings'])

MCP_HEADERS = ('mcp-protocol-version', 'mcp-session-id')

AGENT_HEADERS = (*MCP_HEADERS, 'authorization')


def refuse_agent_transport(request: Request, setting: str = 'redaction', label: str = 'Redaction policies') -> None:
    """
    Refuse a user-only change that comes through an agent transport: MCP
    headers, or any `Authorization` header (the interface never sends
    one, and browsers cannot send it cross-origin since CORS allows only
    `Content-Type`; agent tokens always act as agents).

    Args:
        request: Incoming request.
        setting: The policy, for the error details.
        label: The policy, for the message.

    Raises:
        PermissionDeniedError: The request carries agent transport headers.
    """

    if any(header in request.headers for header in AGENT_HEADERS):
        raise PermissionDeniedError(
            f'{label} can only be changed by the user in the interface',
            details = {'setting': setting},
        )


@router.get('/redaction', response_model=RedactionSettings)
async def get_redaction(settings: AppSettings) -> RedactionSettings:
    """
    The MCP and export redaction policies.
    """

    return await settings.redaction()


@router.put('/redaction', response_model=RedactionSettings)
async def update_redaction(payload: RedactionSettingsUpdate, request: Request, settings: AppSettings) -> RedactionSettings:
    """
    Change the redaction policies (user only).

    Announces `settings.updated` with key `redaction`.
    """

    refuse_agent_transport(request)

    return await settings.set_redaction(payload)


@router.get('/intruder', response_model=IntruderSettings)
async def get_intruder(intruder: Intruder) -> IntruderSettings:
    """
    What agents may do with Intruder (`allowed` or `preview`).
    """

    return await intruder.policy.get()


@router.put('/intruder', response_model=IntruderSettings)
async def update_intruder(payload: IntruderSettings, request: Request, intruder: Intruder) -> IntruderSettings:
    """
    Change the Intruder agent policy (user only). Announces
    `settings.updated` with key `intruder.agents`.
    """

    refuse_agent_transport(request, 'intruder.agents', 'The Intruder agent policy')

    return await intruder.policy.set(payload)


def switch_read(enabled: bool, request: Request, container: ContainerDep) -> McpSwitchRead:
    """
    The switch with this machine's launch facts.
    """

    facts = launcher(request.scope.get('server'), container.settings.API_HOST)

    return McpSwitchRead(enabled=enabled, launcher=LauncherRead(**facts.__dict__))


@router.get('/mcp', response_model=McpSwitchRead)
async def get_mcp(request: Request, container: ContainerDep, connections: Connections) -> McpSwitchRead:
    """
    Whether agents may reach Phantom over MCP and the Bridge, and how a
    local agent launches `backend/mcp_server.py` on this machine.
    """

    return switch_read(await connections.switch.enabled(), request, container)


@router.put('/mcp', response_model=McpSwitchRead)
async def update_mcp(payload: McpSwitchUpdate, request: Request, container: ContainerDep, connections: Connections) -> McpSwitchRead:
    """
    Turn MCP on or off (user only). Off closes every open agent stream
    and refuses agents with `503 mcp_disabled`. Announces
    `settings.updated` with key `mcp.enabled`.
    """

    refuse_agent_transport(request, 'mcp.enabled', 'The MCP switch')

    return switch_read(await connections.switch.set(payload.enabled), request, container)
