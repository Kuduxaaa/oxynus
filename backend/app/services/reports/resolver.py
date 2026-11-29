"""
A report resolved now: its sections with the live data of every finding,
evidence request, evidence file and embedded note, and the current label
of every `[[kind:id]]` reference.

Nothing a report shows is copied into it. Each read asks the database,
one query per kind of object, so a fix to a finding or the deletion of a
request shows in the next rendering; a snapshot stores the resolved
document to freeze it.
"""

from typing import Any, Dict, List, Optional, Sequence

from app.core.notes.links import distinct_links
from app.core.reports.document import DocSection, EvidenceData, FileEvidenceData, FindingData, ReportDocument
from app.core.reports.limits import MAX_REFERENCES_PER_REPORT
from app.core.reports.references import collect, label_key
from app.models import FileAttachment, Finding, Report, ReportSection
from app.repositories.file_attachment import FileAttachmentRepository
from app.schemas.reports import SectionRead
from app.services.notes.link_service import NoteLinkService
from app.services.notes.views import as_utc
from app.services.reports.access import ReportAccess
from app.services.reports.views import section_read, utcnow
from app.services.vault_service import VaultService


DEFAULT_PORTS = {'http': 80, 'https': 443}

MAX_MATCHES = 20


def flow_url(row: Dict[str, Any]) -> str:
    """
    The URL of a stored request, the port only when not the default.
    """

    port = '' if DEFAULT_PORTS.get(row['scheme']) == row['port'] else f':{row["port"]}'
    query = f'?{row["query"]}' if row.get('query') else ''

    return f'{row["scheme"]}://{row["host"]}{port}{row["path"]}{query}'


def evidence_of(flow_id: int, row: Optional[Dict[str, Any]]) -> EvidenceData:
    """
    One evidence request, or a missing marker.
    """

    if row is None:
        return EvidenceData(flow_id=flow_id, exists=False)

    source = getattr(row['source'], 'value', row['source']) or 'proxy'
    captured = as_utc(row['created_at']).isoformat(timespec='seconds') if row.get('created_at') else None

    return EvidenceData(
        flow_id     = flow_id,
        method      = row['method'],
        url         = flow_url(row),
        status_code = row['status_code'],
        source      = str(source),
        captured_at = captured,
    )


def file_evidence(item: FileAttachment) -> FileEvidenceData:
    """
    One evidence file as it was pinned; the file's current state is not
    read, so the report shows what was evidence.
    """

    return FileEvidenceData(
        name     = item.name,
        sha256   = item.sha256,
        size     = item.size,
        revision = item.revision,
        note     = item.note,
        exists   = item.file_id is not None,
    )


def finding_data(finding_id: int, finding: Optional[Finding]) -> FindingData:
    """
    The fields of a finding a report shows, or a missing marker.
    """

    if finding is None:
        return FindingData(id=finding_id, exists=False)

    evidence = finding.evidence if isinstance(finding.evidence, dict) else {}
    matches = [
        {'method': item.get('method'), 'url': item.get('url'), 'status_code': item.get('status_code')}
        for item in (evidence.get('matches') or [])[:MAX_MATCHES]
        if isinstance(item, dict)
    ]

    return FindingData(
        id                 = finding.id,
        title              = finding.title,
        severity           = finding.severity.value,
        status             = finding.status.value,
        cvss_score         = finding.cvss_score,
        cwe_id             = finding.cwe_id,
        cve_id             = finding.cve_id,
        target             = finding.target.identifier if finding.target is not None else None,
        affected_url       = finding.affected_url,
        affected_parameter = finding.affected_parameter,
        description        = finding.description,
        poc                = finding.poc,
        remediation        = finding.remediation,
        matches            = matches,
    )


class ReportResolver(ReportAccess):
    """
    Resolve reports for reading, rendering and validation.
    """

    async def labels(self, vault_id: int, bodies: Sequence[str]) -> Dict[str, Optional[str]]:
        """
        Current labels of everything the texts reference, by `kind:id`.
        """

        pairs = collect(bodies)[:MAX_REFERENCES_PER_REPORT]
        found = await NoteLinkService(self.session, self.bus).labels(vault_id, pairs) if pairs else {}

        return {label_key(kind, object_id): label for (kind, object_id), label in found.items()}

    async def document(self, report: Report, sections: Optional[List[ReportSection]] = None) -> ReportDocument:
        """
        The report resolved now.

        Args:
            report: The report.
            sections: Its sections, when already loaded.

        Returns:
            The document every renderer reads.
        """

        rows = sections if sections is not None else await self.sections.of_report(report.id)
        vault = await VaultService(self.session, self.bus).get(report.vault_id)

        findings = await self.sources.findings(report.vault_id, [row.finding_id for row in rows if row.finding_id is not None])
        flows = await self.sources.flows(report.vault_id, [flow_id for row in rows for flow_id in row.evidence_flow_ids or []])
        notes = await self.sources.notes(report.vault_id, [row.note_id for row in rows if row.note_id is not None])
        attached = await FileAttachmentRepository(self.session).of_objects(report.vault_id, 'finding', list(findings))

        resolved = []

        for row in rows:
            note = notes.get(row.note_id) if row.note_id is not None else None

            resolved.append(DocSection(
                id         = row.id,
                kind       = row.kind,
                title      = row.title,
                body       = row.body,
                included   = row.included,
                finding    = finding_data(row.finding_id, findings.get(row.finding_id)) if row.finding_id is not None else None,
                evidence   = [evidence_of(flow_id, flows.get(flow_id)) for flow_id in row.evidence_flow_ids or []],
                files      = [file_evidence(item) for item in attached.get(row.finding_id, [])] if row.finding_id is not None else [],
                note_id    = row.note_id,
                note_title = note[0] if note else None,
                note_body  = note[1] if note else '',
            ))

        texts = [text for section in resolved for text in (section.body, section.note_body)]
        texts += [text or '' for section in resolved if section.finding for text in (section.finding.description, section.finding.poc, section.finding.remediation)]

        return ReportDocument(
            title        = report.title,
            template     = report.template,
            status       = report.status,
            branding     = dict(report.branding or {}),
            meta         = dict(report.meta or {}),
            sections     = resolved,
            labels       = await self.labels(report.vault_id, texts),
            scope        = {'target_domain': vault.target_domain, **(vault.scope_rules or {})},
            generated_at = utcnow().isoformat(timespec='seconds'),
        )

    async def section_reads(self, report: Report, rows: List[ReportSection]) -> List[SectionRead]:
        """
        Sections with references resolved, live findings and open
        comment counts, a few queries for all of them.
        """

        findings = await self.sources.findings(report.vault_id, [row.finding_id for row in rows if row.finding_id is not None])
        labels = await self.labels(report.vault_id, [row.body for row in rows])
        comments = await self.comments.of_report(report.id, resolved=False)
        open_by_section: Dict[int, int] = {}

        for comment in comments:
            if comment.section_id is not None:
                open_by_section[comment.section_id] = open_by_section.get(comment.section_id, 0) + 1

        reads = []

        for row in rows:
            links = [
                NoteLinkService.link(kind, object_id, labels.get(label_key(kind, object_id)))
                for kind, object_id in distinct_links(row.body)
            ]
            finding = findings.get(row.finding_id) if row.finding_id is not None else None

            reads.append(section_read(row, finding, links, open_by_section.get(row.id, 0)))

        return reads
