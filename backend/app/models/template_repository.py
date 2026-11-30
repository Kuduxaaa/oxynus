"""
Template repositories (`docs/guides/signatures.md`, "Template
repositories"): an HTTPS bundle of YAML signatures pinned by its
SHA-256. A fetched bundle that differs from the pinned one waits in
`pending` with its review until the user approves it; nothing changes
before that. Signatures it installed carry `repository` in their
metadata and `repo:<id>/<path>` as their source path.
"""

from sqlalchemy import JSON, Column, DateTime, Integer, String, func

from app.database import Base


class TemplateRepository(Base):
    __tablename__ = 'template_repositories'

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False, unique=True)
    url = Column(String(1000), nullable=False)
    pinned_version = Column(String(50), nullable=True)
    pinned_sha256 = Column(String(64), nullable=True)
    installed_at = Column(DateTime(timezone=True), nullable=True)
    checked_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(16), nullable=False, default='new', server_default='new')
    message = Column(String(300), nullable=True)
    pending = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
