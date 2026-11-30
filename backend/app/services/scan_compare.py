"""
Scan comparison, re-run and diagnostics (`docs/guides/scans.md`,
"Compare, re-run and diagnostics").

- **Compare.** What a scan observed (every finding an engine reported,
  new or already known, kept in `result_summary.observed`) against
  another scan of the same target, by default the last finished one
  before it: issues new in this scan, still present, and no longer
  observed. Scans from before observations were kept fall back to the
  findings they created.
- **Re-run.** A new scan of the same target with the same start URL and
  configuration, through the same checks as a new scan: scope, engagement
  rules and the emergency stop are evaluated again now, never inherited.
- **Diagnostics.** One JSON document with the configuration, timings,
  summary (blocked hosts, TLS failures, counts) and the stored log, for a
  bug report or an audit.
"""

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select

from app.config import settings
from app.core.exceptions import NotFoundError
from app.models import Finding, Scan, ScanStatus
from app.schemas.scan import ScanComparison, ScanConfig, ScanCreate, ScanRead
from app.services.scan_service import ScanService


Key = Tuple[str, str]


def key_of(item: Dict[str, Any]) -> Key:
    source = f'signature:{item["signature_pk"]}' if item.get('signature_pk') is not None else f'title:{(item.get("title") or "").strip().lower()}'

    return source, (item.get('url') or '').strip()


class ScanCompareService(ScanService):
    """
    Compare, re-run and describe scans.
    """

    async def observed(self, scan: Scan) -> List[Dict[str, Any]]:
        """
        What a scan observed: its stored observations, or for older scans
        the findings it created.
        """

        stored = (scan.result_summary or {}).get('observed')

        if stored is not None:
            return list(stored)

        rows = (await self.session.execute(select(Finding).where(Finding.scan_id == scan.id))).scalars().all()

        return [{'signature_pk': row.signature_id, 'title': row.title, 'severity': row.severity.value, 'url': row.affected_url} for row in rows]

    async def previous(self, scan: Scan) -> Optional[Scan]:
        return (await self.session.execute(
            select(Scan)
            .where(Scan.target_id == scan.target_id, Scan.id < scan.id, Scan.status == ScanStatus.COMPLETED)
            .order_by(Scan.id.desc())
            .limit(1)
        )).scalar_one_or_none()

    async def findings_by_key(self, target_id: int) -> Dict[Key, int]:
        rows = (await self.session.execute(select(Finding).where(Finding.target_id == target_id))).scalars().all()

        return {key_of({'signature_pk': row.signature_id, 'title': row.title, 'url': row.affected_url}): row.id for row in rows}

    async def compare(self, vault_id: int, scan_id: int, other_id: Optional[int] = None) -> ScanComparison:
        """
        This scan against another of the same target (default: the last
        finished one before it).

        Raises:
            NotFoundError: A scan is not in the vault, or the other scan is
                of another target.
        """

        scan = await self.get(vault_id, scan_id)
        other = await self.get(vault_id, other_id) if other_id is not None else await self.previous(scan)

        if other is not None and other.target_id != scan.target_id:
            raise NotFoundError('Scan of the same target', other.id)

        mine = {key_of(item): item for item in await self.observed(scan)}
        theirs = {key_of(item): item for item in await self.observed(other)} if other is not None else {}
        findings = await self.findings_by_key(scan.target_id)

        def items(keys) -> List[Dict[str, Any]]:
            found = []

            for key in sorted(keys, key=lambda value: (value[0], value[1])):
                item = mine.get(key) or theirs.get(key) or {}
                found.append({'title': item.get('title'), 'severity': item.get('severity'), 'url': item.get('url'), 'finding_id': findings.get(key)})

            return found

        return ScanComparison(
            scan_id    = scan.id,
            other_id   = other.id if other is not None else None,
            new        = items(set(mine) - set(theirs)),
            persisting = items(set(mine) & set(theirs)),
            gone       = items(set(theirs) - set(mine)),
        )

    async def rerun(self, vault_id: int, scan_id: int) -> ScanRead:
        """
        Queue the same scan again, checked like a new one.
        """

        scan = await self.get(vault_id, scan_id)
        config = dict(scan.config or {})
        url = config.pop('url', None)

        return await self.create(vault_id, ScanCreate(target_id=scan.target_id, url=url, config=ScanConfig.model_validate(config)))

    async def diagnostics(self, vault_id: int, scan_id: int) -> Dict[str, Any]:
        """
        The scan's configuration, timings, summary and log as one
        document.
        """

        scan = await self.get(vault_id, scan_id)
        summary = dict(scan.result_summary or {})

        return {
            'phantom_version': settings.VERSION,
            'scan':            {
                'id':               scan.id,
                'target_id':        scan.target_id,
                'status':           scan.status.value,
                'triggered_by':     getattr(scan, 'triggered_by', None),
                'error_message':    scan.error_message,
                'created_at':       scan.created_at.isoformat() if scan.created_at else None,
                'started_at':       scan.started_at.isoformat() if scan.started_at else None,
                'completed_at':     scan.completed_at.isoformat() if scan.completed_at else None,
                'duration_seconds': scan.duration_seconds,
                'findings_count':   scan.findings_count,
            },
            'config':          scan.config or {},
            'summary':         {key: value for key, value in summary.items() if key not in ('log', 'observed')},
            'observed':        summary.get('observed', []),
            'log':             summary.get('log', []),
        }
