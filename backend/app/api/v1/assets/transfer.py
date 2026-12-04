"""
Asset sync, import, export and graph endpoints (`docs/guides/assets.md`).

Registered before the inventory routes, so `/assets/sync` or
`/assets/graph` are never read as an asset id. `X-Phantom-Redacted`
says whether an export masked credentials and `X-Phantom-Entries` how
many assets it holds.
"""

from typing import Optional

from fastapi import APIRouter, Query, Response

from app.api.deps import Assets, ContainerDep, Proxy
from app.api.v1.assets.params import Filter
from app.core.assets.limits import DEFAULT_GRAPH_NODES, MAX_GRAPH_DEPTH, MAX_GRAPH_NODES
from app.api.v1.connections.guard import UserOnly
from app.schemas.assets import GraphRead, ImportRequest, ImportResult, IntrospectRequest, IntrospectResult, CertificateResult, PortScanRequest, PortScanResult, ProbeRequest, ProbeResult, ResolveRequest, ResolveResult, ScriptAnalysis, SubdomainRequest, SubdomainResult, SyncResult, WebSocketResult
from app.services.assets.introspect import introspect
from app.core.assets.ports import PORTS
from app.runtime.safety import refuse_if_halted
from app.services.assets.ports import scan_vault
from app.services.assets.probe import probe_hosts
from app.services.assets.certificates import collect as collect_certificates
from app.services.assets.websockets import find_websockets
from app.services.assets.scripts import analyze_scripts
from app.services.assets.resolve import find_subdomains, resolve_vault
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


@router.post('/resolve', response_model=ResolveResult, dependencies=UserOnly)
async def resolve_assets(vault_id: int, payload: ResolveRequest, assets: Assets) -> ResolveResult:
    """
    Resolve the vault's in-scope names through the system resolver and
    import the addresses as discovered assets linked to their names.
    """

    await assets.inventory.vault(vault_id)
    resolution, imported = await resolve_vault(assets, vault_id, payload.names)

    return ResolveResult(resolved=resolution.resolved, failed=resolution.failed, records=resolution.zone, imported=imported)


@router.post('/graphql-introspection', response_model=IntrospectResult, dependencies=UserOnly)
async def introspect_graphql(vault_id: int, payload: IntrospectRequest, assets: Assets, proxy: Proxy) -> IntrospectResult:
    """
    Ask a GraphQL endpoint for its schema (a scope-checked replay, kept in
    history) and import it as a GraphQL inventory.
    """

    outcome = await introspect(proxy, assets, vault_id, payload.url)

    return IntrospectResult(flow_id=outcome.flow.id, status_code=outcome.flow.status_code, imported=outcome.imported, reason=outcome.reason)


@router.post('/certificates', response_model=CertificateResult, dependencies=UserOnly)
async def collect_vault_certificates(vault_id: int, payload: ProbeRequest, assets: Assets, container: ContainerDep) -> CertificateResult:
    """
    Read the TLS certificates of the vault's in-scope HTTPS services (one
    handshake each, under the scope and engagement rules) into the
    inventory.
    """

    refuse_if_halted(container.safety, 'scan')

    vault = await assets.inventory.vault(vault_id)

    return CertificateResult(**await collect_certificates(assets, vault, container.engagement, payload.hosts))


@router.post('/websockets', response_model=WebSocketResult, dependencies=UserOnly)
async def find_vault_websockets(vault_id: int, payload: ProbeRequest, assets: Assets, container: ContainerDep) -> WebSocketResult:
    """
    Try a WebSocket upgrade on common paths of the vault's in-scope web
    services (scope, excluded networks and engagement rules checked per
    host) and add the ones that upgrade to the inventory.
    """

    refuse_if_halted(container.safety, 'scan')

    vault = await assets.inventory.vault(vault_id)

    return WebSocketResult(**await find_websockets(assets, vault, container.engagement, payload.hosts))


@router.post('/probe', response_model=ProbeResult, dependencies=UserOnly)
async def probe_web_services(vault_id: int, payload: ProbeRequest, assets: Assets, proxy: Proxy) -> ProbeResult:
    """
    GET / of each in-scope host as a recorded replay, then sync the
    inventory so the answers' technologies and services are read.
    """

    await assets.inventory.vault(vault_id)
    result, synced = await probe_hosts(proxy, assets, vault_id, payload.hosts)

    return ProbeResult(
        answered = [{'host': host, 'url': url, 'status': status} for host, url, status in result.answered],
        failed   = [{'host': host, 'reason': reason} for host, reason in result.failed],
        synced   = synced,
    )


@router.post('/ports', response_model=PortScanResult, dependencies=UserOnly)
async def scan_vault_ports(vault_id: int, payload: PortScanRequest, assets: Assets, container: ContainerDep) -> PortScanResult:
    """
    Connect-scan common ports of the vault's in-scope hosts (scope,
    excluded networks and engagement rules checked per host) and import
    the open ones as services.
    """

    refuse_if_halted(container.safety, 'scan')

    vault = await assets.inventory.vault(vault_id)
    result, imported = await scan_vault(assets, vault, container.engagement, payload.hosts)

    return PortScanResult(
        scanned  = result.scanned,
        open     = result.open,
        ports    = len(PORTS),
        skipped  = [{'host': host, 'reason': reason} for host, reason in result.skipped],
        imported = imported,
    )


@router.post('/subdomains', response_model=SubdomainResult, dependencies=UserOnly)
async def find_vault_subdomains(vault_id: int, payload: SubdomainRequest, assets: Assets) -> SubdomainResult:
    """
    Try common names under the vault's in-scope domains and import those
    that resolve; wildcard domains are reported and skipped.
    """

    await assets.inventory.vault(vault_id)
    discovery, imported = await find_subdomains(assets, vault_id, payload.domains)

    return SubdomainResult(domains=discovery.domains, tried=discovery.tried, found=discovery.found, wildcard=discovery.wildcard, imported=imported)


@router.post('/scripts', response_model=ScriptAnalysis, dependencies=UserOnly)
async def analyze_script_endpoints(vault_id: int, assets: Assets) -> ScriptAnalysis:
    """
    Read the JavaScript in the vault's history and add the endpoints it
    names as discovered assets; nothing is sent.
    """

    vault = await assets.inventory.vault(vault_id)
    result = await analyze_scripts(assets.session, vault)

    return ScriptAnalysis(**result)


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
