"""
Scan and engine endpoints.
"""

from typing import List, Optional

from fastapi import APIRouter, Query, status

from app.api.deps import Scans
from app.models import ScanStatus
from app.schemas.scan import EngineInfo, ScanCreate, ScanDetail, ScanRead


router = APIRouter(tags=['scans'])


@router.get('/engines', response_model=List[EngineInfo])
async def list_engines(scans: Scans) -> List[EngineInfo]:
    """
    List engines available for scan pipelines.
    """

    return scans.engines()


@router.get('/vaults/{vault_id}/scans', response_model=List[ScanRead])
async def list_scans(
    vault_id:    int,
    scans:       Scans,
    target_id:   Optional[int] = None,
    scan_status: Optional[ScanStatus] = Query(default=None, alias='status'),
) -> List[ScanRead]:
    """
    List scans, newest first.
    """

    return await scans.list(vault_id, target_id, scan_status)


@router.post('/vaults/{vault_id}/scans', response_model=ScanRead, status_code=status.HTTP_202_ACCEPTED)
async def create_scan(vault_id: int, payload: ScanCreate, scans: Scans) -> ScanRead:
    """
    Validate and queue a scan; progress is streamed over the realtime channel.
    """

    return await scans.create(vault_id, payload)


@router.get('/vaults/{vault_id}/scans/{scan_id}', response_model=ScanDetail)
async def get_scan(vault_id: int, scan_id: int, scans: Scans) -> ScanDetail:
    """
    Get a scan with its activity log.
    """

    return await scans.detail(vault_id, scan_id)


@router.post('/vaults/{vault_id}/scans/{scan_id}/cancel', response_model=ScanRead)
async def cancel_scan(vault_id: int, scan_id: int, scans: Scans) -> ScanRead:
    """
    Cancel a queued or running scan.
    """

    return await scans.cancel(vault_id, scan_id)


@router.delete('/vaults/{vault_id}/scans/{scan_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_scan(vault_id: int, scan_id: int, scans: Scans) -> None:
    """
    Delete a finished scan; its findings are kept.
    """

    await scans.delete(vault_id, scan_id)
