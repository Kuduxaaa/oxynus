"""
The change history of findings (`docs/guides/findings.md`, "History"):
one row per change of status, severity, CVSS or severity rationale, with
who made it and the values before and after. Never edited; deleted with
the finding.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, func

from app.database import Base


class FindingEvent(Base):
    __tablename__ = 'finding_events'

    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey('findings.id', ondelete='CASCADE'), nullable=False)
    field = Column(String(24), nullable=False)
    before = Column(String(500), nullable=True)
    after = Column(String(500), nullable=True)
    actor = Column(String(8), nullable=False, default='user', server_default='user')
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index('ix_finding_event_finding', 'finding_id', 'id'),
    )
