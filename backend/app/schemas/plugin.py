"""
Installed plugins and what they contribute (`docs/plugins/index.md`).
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.core.plugins.manifest import Permission
from app.schemas.common import UTCDateTime


class PluginPermission(BaseModel):
    """
    One permission the plugin asks for, what it means, and whether the
    user granted it.
    """

    id:          Permission
    description: str
    granted:     bool


class PluginContribution(BaseModel):
    """
    One report format, importer or renderer.
    """

    plugin:      str
    plugin_name: str
    kind:        Literal['report_format', 'importer', 'renderer']
    id:          str
    label:       str
    extension:   Optional[str] = None
    media_type:  Optional[str] = None
    extensions:  List[str] = Field(default_factory=list)
    media_types: List[str] = Field(default_factory=list)


class PluginRead(BaseModel):
    """
    An installed plugin.

    `disabled_reason`: `new` (installed, waiting for consent), `user`,
    `permissions` (an update asks for more than was granted), or
    `failures` (it failed several times in a row).
    """

    id:               int
    plugin_id:        str
    name:             str
    version:          str
    previous_version: Optional[str] = None
    description:      str = ''
    author:           str = ''
    license:          str = ''
    homepage:         Optional[str] = None
    sdk:              int
    digest:           str
    size:             int
    enabled:          bool
    disabled_reason:  Optional[str] = None
    pinned:           bool
    permissions:      List[PluginPermission]
    contributions:    List[PluginContribution]
    failures:         int
    last_error:       Optional[str] = None
    last_error_at:    Optional[UTCDateTime] = None
    last_used_at:     Optional[UTCDateTime] = None
    installed_at:     UTCDateTime
    updated_at:       UTCDateTime


class PluginEnable(BaseModel):
    """
    The user's consent: the permissions they grant. Every permission the
    plugin asks for must be granted for it to run.
    """

    permissions: List[Permission] = Field(max_length=8)


class PluginUpdate(BaseModel):
    """
    Pin or unpin: a pinned plugin refuses updates.
    """

    pinned: bool


class PluginRenderRead(BaseModel):
    """
    A body shown by a plugin renderer: plain text.
    """

    text:   str
    masked: bool
