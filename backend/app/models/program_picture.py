"""
A program's picture as Phantom downloaded it (`docs/guides/programs.md`,
"Pictures"), kept apart from the program row so listing programs stays
light. A row without data records a download that failed, so it is not
tried again on every request; `source_url` is the address it came from,
so a new address from the platform is fetched again.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary, String

from app.database import Base


class ProgramPicture(Base):
    __tablename__ = 'program_pictures'

    program_id = Column(Integer, ForeignKey('bounty_programs.id', ondelete='CASCADE'), primary_key=True)
    data = Column(LargeBinary, nullable=True)
    mime = Column(String(32), nullable=True)
    source_url = Column(String(1000), nullable=False)
    fetched_at = Column(DateTime(timezone=True), nullable=False)
