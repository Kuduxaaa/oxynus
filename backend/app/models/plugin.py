"""
An installed plugin (`docs/plugins/index.md`).

The package's files live in `PLUGINS_DIR/<plugin id>/<version>/`; this row
holds the validated manifest, the archive digest, and the user's
decisions: whether it runs (`enabled`), which permissions they granted,
and whether updates are refused (`pinned`). A plugin is installed
disabled and runs only after the user grants every permission it asks
for. An update that asks for more disables it again until the user
grants the new set, so a plugin never gains a permission by updating.
Repeated failures disable it too (`disabled_reason = failures`).
"""

from sqlalchemy import JSON, Boolean, Column, DateTime, Integer, String, Text, false, func

from app.database import Base


class InstalledPlugin(Base):
    __tablename__ = 'plugins'

    id = Column(Integer, primary_key=True)
    plugin_id = Column(String(60), nullable=False, unique=True)
    name = Column(String(80), nullable=False)
    version = Column(String(20), nullable=False)
    previous_version = Column(String(20), nullable=True)
    manifest = Column(JSON, nullable=False)
    digest = Column(String(64), nullable=False)
    size = Column(Integer, nullable=False, default=0)
    enabled = Column(Boolean, nullable=False, default=False, server_default=false())
    disabled_reason = Column(String(16), nullable=True)
    pinned = Column(Boolean, nullable=False, default=False, server_default=false())
    granted = Column(JSON, nullable=False, default=list)
    failures = Column(Integer, nullable=False, default=0, server_default='0')
    last_error = Column(Text, nullable=True)
    last_error_at = Column(DateTime(timezone=True), nullable=True)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    installed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
