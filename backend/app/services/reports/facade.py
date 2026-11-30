"""
The report services of one unit of work.

Routers and MCP tools take this facade, so both interfaces build the same
services the same way.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.services.reports.render_service import ReportRenderService
from app.services.reports.report_service import ReportService
from app.services.reports.review_service import ReportReviewService
from app.services.reports.revisions import ReportRevisionService
from app.services.reports.section_service import ReportSectionService


class ReportServices:
    """
    Reports, sections, review and renderings bound to one session.

    Attributes:
        session: Database session of the unit of work.
        bus: Event bus for change announcements.
    """

    def __init__(self, session: AsyncSession, bus: EventBus):
        self.session = session
        self.bus = bus

    @property
    def reports(self) -> ReportService:
        """
        List, read, create, change and delete reports.
        """

        return ReportService(self.session, self.bus)

    @property
    def sections(self) -> ReportSectionService:
        """
        Add, change, remove, reorder and refresh sections.
        """

        return ReportSectionService(self.session, self.bus)

    @property
    def revisions(self) -> ReportRevisionService:
        """
        Kept versions of sections: list and restore.
        """

        return ReportRevisionService(self.session, self.bus)

    @property
    def review(self) -> ReportReviewService:
        """
        Comments, status and snapshots.
        """

        return ReportReviewService(self.session, self.bus)

    @property
    def renders(self) -> ReportRenderService:
        """
        Validation, previews and exports.
        """

        return ReportRenderService(self.session, self.bus)
