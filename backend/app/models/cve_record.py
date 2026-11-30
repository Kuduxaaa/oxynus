"""
Published data about one CVE, shared by every finding that names it
(`docs/guides/findings.md`, "CVE enrichment"). Read again when older
than a day. It never changes a finding's own score.
"""

from sqlalchemy import JSON, Column, DateTime, String

from app.database import Base


class CveRecord(Base):
    __tablename__ = 'cve_records'

    cve_id = Column(String(32), primary_key=True)
    nvd = Column(JSON, nullable=True)
    epss = Column(JSON, nullable=True)
    kev = Column(JSON, nullable=True)
    errors = Column(JSON, nullable=True)
    fetched_at = Column(DateTime(timezone=True), nullable=False)
