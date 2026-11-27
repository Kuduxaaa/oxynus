"""
Proxy control, HTTP history and replay endpoints.
"""

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.api.deps import ContainerDep, Proxy
from app.repositories import FlowFilter
from app.schemas.proxy import FlowDetail, FlowSummary, HostSummary, ProxyControl, ProxyStatus, ReplayRequest


router = APIRouter(tags=['proxy'])


@router.get('/proxy/status', response_model=ProxyStatus)
async def proxy_status(container: ContainerDep) -> ProxyStatus:
    """
    Current proxy state.
    """

    return container.proxy.status()


@router.post('/proxy/start', response_model=ProxyStatus)
async def start_proxy(payload: ProxyControl, container: ContainerDep) -> ProxyStatus:
    """
    Start capturing traffic into a vault.
    """

    return await container.proxy.start(payload.vault_id)


@router.post('/proxy/stop', response_model=ProxyStatus)
async def stop_proxy(container: ContainerDep) -> ProxyStatus:
    """
    Stop the proxy listener.
    """

    return await container.proxy.stop()


@router.put('/proxy/vault', response_model=ProxyStatus)
async def set_proxy_vault(payload: ProxyControl, container: ContainerDep) -> ProxyStatus:
    """
    Route captured traffic to another vault.
    """

    return await container.proxy.set_vault(payload.vault_id)


@router.get('/proxy/ca.pem', response_class=FileResponse)
async def download_ca(container: ContainerDep) -> FileResponse:
    """
    Download the interception CA certificate (public part only).
    """

    path = Path(container.proxy.certs.ca_cert_path)

    return FileResponse(path, media_type='application/x-pem-file', filename='phantom-ca.pem')


@router.get('/vaults/{vault_id}/flows', response_model=List[FlowSummary])
async def list_flows(
    vault_id:     int,
    proxy:        Proxy,
    before_id:    Optional[int] = None,
    in_scope:     Optional[bool] = None,
    host:         Optional[str] = Query(default=None, max_length=255),
    method:       Optional[str] = Query(default=None, max_length=16),
    status_class: Optional[int] = Query(default=None, ge=1, le=5),
    search:       Optional[str] = Query(default=None, max_length=255),
    limit:        int = Query(default=200, ge=1, le=1000),
) -> List[FlowSummary]:
    """
    Page through HTTP history, newest first.
    """

    criteria = FlowFilter(
        before_id    = before_id,
        in_scope     = in_scope,
        host         = host,
        method       = method,
        status_class = status_class,
        search       = search,
        limit        = limit,
    )

    return await proxy.history(vault_id, criteria)


@router.get('/vaults/{vault_id}/flows/hosts', response_model=List[HostSummary])
async def list_hosts(vault_id: int, proxy: Proxy) -> List[HostSummary]:
    """
    Hosts seen in HTTP history.
    """

    return await proxy.hosts(vault_id)


@router.get('/vaults/{vault_id}/flows/{flow_id}', response_model=FlowDetail)
async def get_flow(vault_id: int, flow_id: int, proxy: Proxy) -> FlowDetail:
    """
    Full request and response of one flow.
    """

    return await proxy.get(vault_id, flow_id)


@router.delete('/vaults/{vault_id}/flows')
async def clear_flows(vault_id: int, proxy: Proxy) -> dict:
    """
    Delete the vault's HTTP history.
    """

    return {'deleted': await proxy.clear(vault_id)}


@router.post('/vaults/{vault_id}/replay', response_model=FlowDetail)
async def replay(vault_id: int, payload: ReplayRequest, proxy: Proxy) -> FlowDetail:
    """
    Send a request from the replay tool; it is recorded in history.
    """

    return await proxy.replay(vault_id, payload)
