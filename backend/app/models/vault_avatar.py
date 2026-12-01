"""
A vault's picture in the vault column (`docs/guides/vaults.md`,
"Appearance"): a small image the user uploads or takes from the linked
program, kept apart from the vault row so listing vaults stays light.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary, String, func

from app.database import Base


class VaultAvatar(Base):
    __tablename__ = 'vault_avatars'

    vault_id = Column(Integer, ForeignKey('vaults.id', ondelete='CASCADE'), primary_key=True)
    data = Column(LargeBinary, nullable=False)
    mime = Column(String(32), nullable=False)
    source = Column(String(16), nullable=False, default='upload', server_default='upload')
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
