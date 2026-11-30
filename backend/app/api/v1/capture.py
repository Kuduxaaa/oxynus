"""
Capture settings, history retention, pruning and storage statistics
endpoints (`docs/guides/proxy/capture.md`).

Registered before the proxy router, so `/vaults/{id}/flows/stats` and
`/vaults/{id}/flows/prune` are matched before `/vaults/{id}/flows/{flow_id}`.
"""

from typing import Optional

from fastapi import APIRouter

from app.api.deps import ContainerDep, Retention
from app.schemas.capture import CaptureSettings, CaptureSettingsUpdate
from app.schemas.proxy import ProxyStatus, SessionLabelUpdate
from app.schemas.retention import FlowStats, PruneRequest, PruneResult, RetentionPolicy, RetentionSettings


router = APIRouter(tags=['capture'])


@router.get('/proxy/capture', response_model=CaptureSettings)
async def capture_settings(container: ContainerDep) -> CaptureSettings:
    """
    What the proxy records, the body limits, the static preset and the
    capture counters since start.
    """

    return container.proxy.capture.settings()


@router.put('/proxy/capture', response_model=CaptureSettings)
async def update_capture_settings(payload: CaptureSettingsUpdate, container: ContainerDep) -> CaptureSettings:
    """
    Replace the capture settings.

    Traffic that is not recorded is still relayed. The body limit applies
    to new exchanges, replay and HAR import.
    """

    return await container.proxy.capture.configure(payload)


@router.put('/proxy/session-label', response_model=ProxyStatus)
async def set_session_label(payload: SessionLabelUpdate, container: ContainerDep) -> ProxyStatus:
    """
    Label every flow captured from now on (`label:` in the history
    search finds them); a null or blank label stops labelling. The label
    is not kept across restarts.
    """

    return await container.proxy.set_session_label(payload.label)


@router.get('/proxy/retention', response_model=RetentionSettings)
async def retention_settings(container: ContainerDep) -> RetentionSettings:
    """
    The retention policy and the outcome of the last scheduled run.
    """

    return container.proxy.retention.settings()


@router.put('/proxy/retention', response_model=RetentionSettings)
async def update_retention_settings(payload: RetentionPolicy, container: ContainerDep) -> RetentionSettings:
    """
    Replace the retention policy; scheduled runs start one interval later.
    """

    return await container.proxy.retention.configure(payload)


@router.get('/vaults/{vault_id}/flows/stats', response_model=FlowStats)
async def flow_stats(vault_id: int, retention: Retention) -> FlowStats:
    """
    Stored flows, body bytes, time range, sources, annotated flows and
    the exchanges the capture filter skipped since start.
    """

    return await retention.stats(vault_id)


@router.post('/vaults/{vault_id}/flows/prune', response_model=PruneResult)
async def prune_flows(vault_id: int, retention: Retention, payload: Optional[PruneRequest] = None) -> PruneResult:
    """
    Apply retention limits to the vault now (or preview with `dry_run`).

    Without `limits` the saved policy's limits apply. Annotated flows are
    kept unless `include_annotated`; the annotations of deleted flows are
    deleted with them.
    """

    return await retention.prune(vault_id, payload or PruneRequest())
