"""
Issue trackers and the tickets made from findings
(`docs/guides/trackers.md`).

A tracker is one project in GitHub, GitLab, Jira or Linear with the
credential to create issues there (encrypted with the configuration
key). A finding ticket links a finding to the issue made from it, with
the issue's last known state.
"""

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text, func

from app.database import Base


class Tracker(Base):
    __tablename__ = 'trackers'

    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False)
    kind = Column(String(10), nullable=False)
    base_url = Column(String(500), nullable=False)
    mode = Column(String(8), nullable=False, default='remote', server_default='remote')
    host = Column(String(255), nullable=True)
    port = Column(Integer, nullable=True)
    project = Column(String(200), nullable=False)
    account = Column(String(200), nullable=True)
    issue_type = Column(String(60), nullable=True)
    labels = Column(String(300), nullable=True)
    token = Column(Text, nullable=False)
    adapter = Column(String(102), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class FindingTicket(Base):
    __tablename__ = 'finding_tickets'

    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey('findings.id', ondelete='CASCADE'), nullable=False)
    tracker_id = Column(Integer, ForeignKey('trackers.id', ondelete='SET NULL'), nullable=True)
    tracker_kind = Column(String(10), nullable=False)
    key = Column(String(60), nullable=False)
    url = Column(String(500), nullable=False)
    closed = Column(Boolean, nullable=False, default=False)
    synced_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (Index('ix_finding_ticket_finding', 'finding_id'),)
