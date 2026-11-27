"""
Validation, preview and export endpoints.

Exports are downloads under the export redaction policy. `X-Phantom-
Redacted` says whether credentials were masked and `X-Phantom-Checksum`
is the SHA-256 of the file. An HTML export is a standalone page whose
Content-Security-Policy allows no script; PDF is that page printed by
the browser.
"""

import os

from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Response

from app.api.deps import Reports
from app.core.reports.kinds import RenderFormat, ReportView
from app.schemas.reports import RenderRead, ValidationRead
from app.services.reports import ReportExport


router = APIRouter(prefix='/vaults/{vault_id}/reports/{report_id}', tags=['reports'])


def download(export: ReportExport) -> Response:
    """
    The HTTP response of an export; the file name in ASCII and UTF-8.
    """

    stem, extension = os.path.splitext(export.filename)
    ascii_stem = stem.encode('ascii', 'ignore').decode('ascii').strip('-') or 'report'

    return Response(
        content    = export.data,
        media_type = export.media_type,
        headers    = {
            'Content-Disposition':     f'attachment; filename="{ascii_stem}{extension}"; filename*=UTF-8\'\'{quote(export.filename)}',
            'X-Content-Type-Options':  'nosniff',
            'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; img-src data:",
            'Cache-Control':           'no-store',
            'X-Phantom-Redacted':      'true' if export.redacted else 'false',
            'X-Phantom-Checksum':      export.checksum,
        },
    )


@router.get('/validate', response_model=ValidationRead)
async def validate_report(vault_id: int, report_id: int, reports: Reports) -> ValidationRead:
    """
    Blocking errors and warnings: required sections, metadata, findings,
    broken references and evidence, credentials in the text, open
    comments.
    """

    return await reports.renders.validate(vault_id, report_id)


@router.get('/render', response_model=RenderRead)
async def render_report(
    vault_id:  int,
    report_id: int,
    reports:   Reports,
    format:    RenderFormat = RenderFormat.MARKDOWN,
    view:      Optional[ReportView] = None,
) -> RenderRead:
    """
    Preview the live report as Markdown or HTML, in the report's default
    view unless `view` is given. Returned as JSON text, as written; show
    HTML only in a sandboxed frame.
    """

    return await reports.renders.preview(vault_id, report_id, format, view)


@router.get('/export')
async def export_report(
    vault_id:  int,
    report_id: int,
    reports:   Reports,
    format:    RenderFormat = RenderFormat.MARKDOWN,
    view:      Optional[ReportView] = None,
    reveal:    Optional[bool] = None,
    force:     bool = False,
) -> Response:
    """
    Download the live report. Validated first: `409` with the errors
    unless `force=true`. The export policy applies: `ask` needs
    `reveal=true|false` (409 without), `redact` refuses `reveal=true`
    (403).
    """

    return download(await reports.renders.export(vault_id, report_id, format, view, reveal, force))


@router.get('/snapshots/{snapshot_id}/export')
async def export_snapshot(
    vault_id:    int,
    report_id:   int,
    snapshot_id: int,
    reports:     Reports,
    format:      RenderFormat = RenderFormat.MARKDOWN,
    view:        Optional[ReportView] = None,
    reveal:      Optional[bool] = None,
) -> Response:
    """
    Download a frozen version, rendered from its stored document, under
    the export policy.
    """

    return download(await reports.renders.export_snapshot(vault_id, report_id, snapshot_id, format, view, reveal))
