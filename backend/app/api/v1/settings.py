"""
Workstation settings endpoints.

The redaction policies decide what agents and exports may see, so only
the user may change them. MCP tools have no way to write them, the
service refuses writes made on an agent's behalf, and this router refuses
requests that arrive with MCP transport headers (a client that tunnels
MCP traffic, or an agent replaying its own session against the API).
"""

from fastapi import APIRouter, Request

from app.api.deps import AppSettings
from app.core.exceptions import PermissionDeniedError
from app.schemas.settings import RedactionSettings, RedactionSettingsUpdate


router = APIRouter(prefix='/settings', tags=['settings'])

MCP_HEADERS = ('mcp-protocol-version', 'mcp-session-id')


def refuse_agent_transport(request: Request) -> None:
    """
    Refuse a policy change that comes through the MCP transport.

    Args:
        request: Incoming request.

    Raises:
        PermissionDeniedError: The request carries MCP transport headers.
    """

    if any(header in request.headers for header in MCP_HEADERS):
        raise PermissionDeniedError(
            'Redaction policies can only be changed by the user in the interface',
            details = {'setting': 'redaction'},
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
