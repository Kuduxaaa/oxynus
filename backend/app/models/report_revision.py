"""
Earlier versions of report sections (`docs/guides/reports.md`,
"Section history"): the title and body a section had before a change,
who wrote that version and when. A burst of edits by the same writer
(autosave while typing) keeps one revision, the text before the burst.
Never edited; deleted with the section.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text, func

from app.database import Base


class ReportSectionRevision(Base):
    __tablename__ = 'report_section_revisions'

    id = Column(Integer, primary_key=True)
    report_id = Column(Integer, ForeignKey('reports.id', ondelete='CASCADE'), nullable=False)
    section_id = Column(Integer, ForeignKey('report_sections.id', ondelete='CASCADE'), nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False, default='')
    actor = Column(String(8), nullable=False, default='user', server_default='user')
    written_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index('ix_report_section_revision_section', 'section_id', 'id'),
    )
