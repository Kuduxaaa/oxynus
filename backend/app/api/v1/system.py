"""
System endpoints.
"""

from typing import Any, Dict

from fastapi import APIRouter

from app.api.deps import ContainerDep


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
