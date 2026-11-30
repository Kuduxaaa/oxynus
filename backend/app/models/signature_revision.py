"""
Earlier templates of a signature (`docs/reference/signatures/index.md`,
"History"): the template a change replaced, with its version, SHA-256,
where it came from (a user edit or a built-in update) and who made the
change. Never edited; deleted with the signature.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, Text, func

from app.database import Base


class SignatureRevision(Base):
    __tablename__ = 'signature_revisions'

    id = Column(Integer, primary_key=True)
    signature_pk = Column(Integer, ForeignKey('signatures.id', ondelete='CASCADE'), nullable=False)
    version = Column(String(50), nullable=True)
    template = Column(Text, nullable=False)
    checksum = Column(String(64), nullable=False)
    source = Column(String(16), nullable=False, default='user', server_default='user')
    actor = Column(String(8), nullable=False, default='user', server_default='user')
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index('ix_signature_revision_signature', 'signature_pk', 'id'),
    )
