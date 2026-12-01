"""
A sealed block of the audit trail (`app.core.audit_chain`).

`from_id` (exclusive) to `to_id` (inclusive) is the id range of the rows
it covers; `block_hash` their hash; `hash` the chain hash linking it to
`prev_hash`, the chain hash of the seal before it.
"""

from sqlalchemy import Column, DateTime, Integer, String, func

from app.database import Base


class AuditSeal(Base):
    __tablename__ = 'audit_seals'

    id = Column(Integer, primary_key=True)
    log = Column(String(24), nullable=False, default='agent_audit', server_default='agent_audit')
    from_id = Column(Integer, nullable=False)
    to_id = Column(Integer, nullable=False)
    rows = Column(Integer, nullable=False)
    block_hash = Column(String(64), nullable=False)
    prev_hash = Column(String(64), nullable=False)
    hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
