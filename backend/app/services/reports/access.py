"""
Lookups, checks and events shared by the report services.

Everything is vault-scoped: a report, section, comment or snapshot of
another vault is reported exactly like one that does not exist. A final
report is locked: every change to its content is refused with
`invalid_state` (409) until a user reopens it.
"""

from typing import List, Sequence

from app.core.exceptions import InvalidStateError, InvalidValueError, NotFoundError
from app.core.reports.kinds import ReportStatus
from app.core.reports.limits import MAX_SECTION_BODY_BYTES
from app.models import Report, ReportComment, ReportSection, ReportSnapshot
from app.repositories import (
    ReportCommentRepository,
    ReportRepository,
    ReportSectionRepository,
    ReportSnapshotRepository,
    ReportSourceRepository,
)
from app.schemas.reports import ReportSummary
from app.services.base import BaseService
from app.services.notes.access import current_actor
from app.services.reports.views import report_summary
from app.services.vault_service import VaultService


EVENT = 'report.updated'

DELETED_EVENT = 'report.deleted'


__all__ = ['DELETED_EVENT', 'EVENT', 'ReportAccess', 'current_actor']


class ReportAccess(BaseService):
    """
    Repositories, ownership checks, the lock and events of the report
    services.
    """

    @property
    def reports(self) -> ReportRepository:
        """
        Report repository bound to this unit of work.
        """

        return ReportRepository(self.session)

    @property
    def sections(self) -> ReportSectionRepository:
        """
        Section repository.
        """

        return ReportSectionRepository(self.session)

    @property
    def snapshots(self) -> ReportSnapshotRepository:
        """
        Snapshot repository.
        """

        return ReportSnapshotRepository(self.session)

    @property
    def comments(self) -> ReportCommentRepository:
        """
        Comment repository.
        """

        return ReportCommentRepository(self.session)

    @property
    def sources(self) -> ReportSourceRepository:
        """
        Findings, requests and notes the reports read.
        """

        return ReportSourceRepository(self.session)

    async def vault(self, vault_id: int) -> None:
        """
        Require the vault of the route or tool call.

        Raises:
            NotFoundError: The vault does not exist.
        """

        await VaultService(self.session, self.bus).get(vault_id)

    async def owned(self, vault_id: int, report_id: int) -> Report:
        """
        A report of a vault.

        Raises:
            NotFoundError: It does not exist or belongs to another vault.
        """

        report = await self.reports.get(report_id)

        if report is None or report.vault_id != vault_id:
            raise NotFoundError('Report', report_id)

        return report

    async def editable(self, vault_id: int, report_id: int) -> Report:
        """
        A report of a vault whose content may change.

        Raises:
            NotFoundError: The report is not found.
            InvalidStateError: The report is final (locked).
        """

        report = await self.owned(vault_id, report_id)

        if report.status == ReportStatus.FINAL.value:
            raise InvalidStateError('This report is final; reopen it to edit', details={'status': report.status})

        return report

    async def section(self, report: Report, section_id: int) -> ReportSection:
        """
        A section of a report.

        Raises:
            NotFoundError: It does not exist or belongs to another report.
        """

        section = await self.sections.get(section_id)

        if section is None or section.report_id != report.id:
            raise NotFoundError('Report section', section_id)

        return section

    async def comment(self, report: Report, comment_id: int) -> ReportComment:
        """
        A comment of a report.

        Raises:
            NotFoundError: It does not exist or belongs to another report.
        """

        comment = await self.comments.get(comment_id)

        if comment is None or comment.report_id != report.id:
            raise NotFoundError('Report comment', comment_id)

        return comment

    async def snapshot(self, report: Report, snapshot_id: int) -> ReportSnapshot:
        """
        A snapshot of a report.

        Raises:
            NotFoundError: It does not exist or belongs to another report.
        """

        snapshot = await self.snapshots.get(snapshot_id)

        if snapshot is None or snapshot.report_id != report.id:
            raise NotFoundError('Report snapshot', snapshot_id)

        return snapshot

    @staticmethod
    def check_body(body: str, field: str = 'body') -> None:
        """
        Refuse a section body over 256 KiB of UTF-8.

        Raises:
            InvalidValueError: The body is too large.
        """

        size = len(body.encode('utf-8'))

        if size > MAX_SECTION_BODY_BYTES:
            raise InvalidValueError(
                f'A section body holds at most {MAX_SECTION_BODY_BYTES // 1024} KiB',
                details = {'field': field, 'limit': MAX_SECTION_BODY_BYTES, 'size': size},
            )

    async def summaries(self, reports: Sequence[Report]) -> List[ReportSummary]:
        """
        Summaries with section, finding, comment and snapshot counts, one
        query per count.
        """

        ids = [report.id for report in reports]
        sections = await self.sections.counts(ids)
        comments = await self.comments.open_counts(ids)
        snapshots = await self.snapshots.counts(ids)

        return [
            report_summary(report, sections.get(report.id, {}), comments.get(report.id, 0), snapshots.get(report.id, 0))
            for report in reports
        ]

    async def touched(self, report: Report) -> None:
        """
        Record that a report's sections or comments changed now.
        """

        await self.reports.touch(report, current_actor())

    async def changed(self, action: str, report: Report) -> None:
        """
        Announce a change: the summary, never section or comment text.
        """

        summary = (await self.summaries([report]))[0].model_dump(mode='json')

        await self.announce(EVENT, {'action': action, 'report': summary}, vault_id=report.vault_id)
