"""
What the researcher keeps around bug bounty programs, besides what the
platform says (`docs/guides/programs.md`): the policy text as it was at
each fetch, and saved views of the program directory.
"""

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, JSON, String, Text, false, func

from app.database import Base


class BountyPolicySnapshot(Base):
    """
    A program's policy text as fetched, kept each time it changed.

    Attributes:
        program_id: The program.
        text: The policy as the platform gave it (Markdown).
        checksum: SHA-256 of the text, to tell changes apart.
        fetched_at: When this version was fetched.
    """

    __tablename__ = 'bounty_policy_snapshots'

    id = Column(Integer, primary_key=True)
    program_id = Column(Integer, ForeignKey('bounty_programs.id', ondelete='CASCADE'), nullable=False)
    text = Column(Text, nullable=False)
    checksum = Column(String(64), nullable=False)
    fetched_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index('ix_bounty_policy_program', 'program_id', 'id'),
    )


class BountyProgramView(Base):
    """
    A saved view of the program directory: its filters, sort and search
    under a name; pinned views come first.

    Attributes:
        name: Unique name.
        query: The directory query (`ProgramViewQuery`).
        pinned: Shown first.
    """

    __tablename__ = 'bounty_program_views'

    id = Column(Integer, primary_key=True)
    name = Column(String(64), nullable=False, unique=True)
    query = Column(JSON, nullable=False, default=dict)
    pinned = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
