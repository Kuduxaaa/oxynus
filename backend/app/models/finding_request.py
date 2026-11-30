"""
Requests of the HTTP history linked to a finding as its evidence
(`docs/guides/findings.md`, "Evidence"): the request that proves it,
with an optional note, who linked it, the application version and the
SHA-256 of the exchange as linked. Deleted with the finding or
with the request.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func

from app.database import Base


class FindingRequest(Base):
    __tablename__ = 'finding_requests'

    id = Column(Integer, primary_key=True)
    finding_id = Column(Integer, ForeignKey('findings.id', ondelete='CASCADE'), nullable=False)
    flow_id = Column(Integer, ForeignKey('proxy_flows.id', ondelete='CASCADE'), nullable=False)
    note = Column(String(200), nullable=True)
    sha256 = Column(String(64), nullable=True)
    app_version = Column(String(16), nullable=True)
    actor = Column(String(8), nullable=False, default='user', server_default='user')
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint('finding_id', 'flow_id', name='uq_finding_request'),
        Index('ix_finding_request_flow', 'flow_id'),
    )
