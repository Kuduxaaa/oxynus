"""
Asset sync, import, export and graph endpoints (`docs/guides/assets.md`).

Registered before the inventory routes, so `/assets/sync` or
`/assets/graph` are never read as an asset id. `X-Phantom-Redacted`
says whether an export masked credentials and `X-Phantom-Entries` how
many assets it holds.
"""

from typing import Optional

from fastapi import APIRouter, Query, Response

from app.api.deps import Assets
from app.api.v1.assets.params import Filter
from app.core.assets.limits import DEFAULT_GRAPH_NODES, MAX_GRAPH_DEPTH, MAX_GRAPH_NODES
from app.schemas.assets import GraphRead, ImportRequest, ImportResult, SyncResult
from app.schemas.assets.fields import ExportFormat


router = APIRouter(prefix='/vaults/{vault_id}/assets', tags=['assets'])


@router.post('/sync', response_model=SyncResult)
async def sync_assets(vault_id: int, assets: Assets) -> SyncResult:
    """
    Read what is new in the vault's research data (targets, scans,
    findings, and up to 20,000 flows past the watermark) into the
    inventory. Announces `assets.synced`.
    """

    return await assets.sync.sync(vault_id)


@router.post('/rebuild', response_model=SyncResult)
async def rebuild_assets(vault_id: int, assets: Assets) -> SyncResult:
    """
    Recompute the derived evidence from all research data; reviews,
    custom fields, notes, imports and manual entries stay.
    """

    return await assets.sync.sync(vault_id, rebuild=True)


@router.post('/import', response_model=ImportResult)
async def import_assets(vault_id: int, payload: ImportRequest, assets: Assets) -> ImportResult:
    """
    Import a CSV, JSON or OpenAPI inventory; `dry_run` (default true)
    previews without saving.
    """

    return await assets.imports.run(vault_id, payload)


@router.get('/export')
async def export_assets(
    vault_id: int,
    assets:   Assets,
    criteria: Filter,
    format:   ExportFormat = 'json',
    reveal:   Optional[bool] = None,
) -> Response:
    """
    The filtered inventory as JSON, CSV or a CycloneDX 1.6 BOM under the export redaction
    policy (`reveal` answers an `ask` policy).
    """

    export = await assets.exports.export(vault_id, criteria, format, reveal)

    return Response(
        content    = export.data,
        media_type = export.media_type,
        headers    = {
            'Content-Disposition':    f'attachment; filename="{export.filename}"',
            'X-Content-Type-Options': 'nosniff',
            'Cache-Control':          'no-store',
            'X-Phantom-Redacted':     'true' if export.redacted else 'false',
            'X-Phantom-Entries':      str(export.count),
        },
    )


@router.get('/graph', response_model=GraphRead)
async def asset_graph(
    vault_id:         int,
    assets:           Assets,
    criteria:         Filter,
    focus:            Optional[int] = Query(default=None, ge=1),
    depth:            int = Query(default=1, ge=1, le=MAX_GRAPH_DEPTH),
    limit:            int = Query(default=DEFAULT_GRAPH_NODES, ge=1, le=MAX_GRAPH_NODES),
    include_findings: bool = True,
    include_targets:  bool = False,
) -> GraphRead:
    """
    Nodes and typed edges around a focus asset (`focus`, `depth` up to
    3) or of the assets the filter selects; bounded, read-only.
    """

    return await assets.graph.graph(vault_id, criteria, focus, depth, limit, include_findings, include_targets)
