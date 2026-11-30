"""
Authorization decisions and request usage of engagements
(`docs/design/engagement-safety.md`, slice B).

A decision is recorded for every active job asked for (a scan, an attack
start or resume, a Repeater send, a replay), allowed or refused, and for
every refusal; requests inside an allowed job are counted per vault and
engagement day in `engagement_usage`, not recorded one by one.
"""

from sqlalchemy import Column, Date, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func

from app.database import Base


class AuthorizationDecision(Base):
    """
    One decision of the engagement gate.
    """

    __tablename__ = 'authorization_decisions'

    id = Column(Integer, primary_key=True)
    vault_id = Column(Integer, ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    actor = Column(String(8), nullable=False)
    agent_id = Column(Integer, ForeignKey('agents.id', ondelete='SET NULL'), nullable=True)
    operation = Column(String(16), nullable=False)
    host = Column(String(255), nullable=True)
    policy_version = Column(Integer, nullable=False)
    outcome = Column(String(8), nullable=False)
    reason = Column(String(32), nullable=True)
    message = Column(String(255), nullable=True)

    __table_args__ = (
        Index('ix_authorization_decisions_vault', 'vault_id', 'id'),
    )


class EngagementUsage(Base):
    """
    Requests Phantom originated for a vault on one engagement day.
    """

    __tablename__ = 'engagement_usage'

    id = Column(Integer, primary_key=True)
    vault_id = Column(Integer, ForeignKey('vaults.id', ondelete='CASCADE'), nullable=False)
    day = Column(Date, nullable=False)
    requests = Column(Integer, nullable=False, default=0)

    __table_args__ = (
        UniqueConstraint('vault_id', 'day', name='uq_engagement_usage_vault_day'),
    )
