"""
System endpoints.

The setup endpoints tell the interface whether to show its first-run
onboarding; diagnostics report the state of every component, to the user
only, since they name local paths and the platform. Finishing setup is user only: requests that arrive with MCP
transport headers or a bearer token are refused here, and the service
refuses calls made on an agent's behalf.
"""

from typing import Any, Dict

from fastapi import APIRouter, Request

from app.api.deps import ContainerDep, Setup
from app.api.v1.settings import AGENT_HEADERS, refuse_agent_transport
from app.core.exceptions import PermissionDeniedError
from app.schemas.setup import SetupRead
from app.services.diagnostics import DiagnosticsService
from app.services.setup_service import SETUP_SETTING


router = APIRouter(prefix='/system', tags=['system'])


@router.get('/health')
async def health() -> Dict[str, str]:
    """
    Liveness probe.

    Returns:
        Static healthy status.
    """

    return {'status': 'ok'}


@router.get('/info')
async def info(container: ContainerDep) -> Dict[str, Any]:
    """
    Product and runtime information for the client.

    Args:
        container: Runtime container.

    Returns:
        Name, version, available engines and proxy status.
    """

    return {
        'name':    container.settings.PROJECT_NAME,
        'version': container.settings.VERSION,
        'engines': [engine.name for engine in container.registry.available()],
        'proxy':   container.proxy.status().model_dump(mode='json'),
    }


@router.get('/diagnostics')
async def diagnostics(request: Request, container: ContainerDep) -> Dict[str, Any]:
    """
    The state of the database and its migrations, file storage and disk,
    scan workers, background tasks and the proxy (user only).

    Raises:
        PermissionDeniedError: The request comes through an agent transport.
    """

    if any(header in request.headers for header in AGENT_HEADERS):
        raise PermissionDeniedError('Diagnostics are shown to the user in the interface only', details={'setting': 'diagnostics'})

    return await DiagnosticsService(container).report()


@router.get('/setup', response_model=SetupRead)
async def get_setup(setup: Setup) -> SetupRead:
    """
    Whether first-run setup is complete, and the vault count. An install
    that already holds vaults counts as set up.
    """

    return await setup.status()


@router.post('/setup/complete', response_model=SetupRead)
async def complete_setup(request: Request, setup: Setup) -> SetupRead:
    """
    Mark first-run setup as finished (user only). Announces
    `settings.updated` with key `setup.completed`.
    """

    refuse_agent_transport(request, SETUP_SETTING, 'Setup')

    return await setup.complete()
