"""
Scan and engine endpoints.
"""

from typing import List, Optional

import json

from fastapi import APIRouter, Query, Response, status

from app.api.deps import Scans
from app.models import ScanStatus
from app.schemas.scan import EngineInfo, ScanComparison, ScanCreate, ScanDetail, ScanRead
from app.services.scan_compare import ScanCompareService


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


@router.get('/vaults/{vault_id}/scans/{scan_id}/compare', response_model=ScanComparison)
async def compare_scan(vault_id: int, scan_id: int, scans: Scans, other_id: Optional[int] = None) -> ScanComparison:
    """
    What this scan observed against another scan of the same target
    (default: the last finished one before it): new, persisting, gone.
    """

    return await ScanCompareService(scans.session, scans.bus, scans.runner, scans.registry).compare(vault_id, scan_id, other_id)


@router.post('/vaults/{vault_id}/scans/{scan_id}/rerun', response_model=ScanRead, status_code=status.HTTP_202_ACCEPTED)
async def rerun_scan(vault_id: int, scan_id: int, scans: Scans) -> ScanRead:
    """
    Queue the same scan again; scope, engagement rules and the emergency
    stop are checked now.
    """

    return await ScanCompareService(scans.session, scans.bus, scans.runner, scans.registry).rerun(vault_id, scan_id)


@router.get('/vaults/{vault_id}/scans/{scan_id}/diagnostics')
async def scan_diagnostics(vault_id: int, scan_id: int, scans: Scans) -> Response:
    """
    The scan's configuration, timings, summary and log as a JSON file.
    """

    document = await ScanCompareService(scans.session, scans.bus, scans.runner, scans.registry).diagnostics(vault_id, scan_id)

    return Response(
        content    = json.dumps(document, ensure_ascii=False, indent=2),
        media_type = 'application/json',
        headers    = {'Content-Disposition': f'attachment; filename="scan-{scan_id}-diagnostics.json"', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'},
    )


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
