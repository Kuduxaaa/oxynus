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
    One report format, importer, renderer or service adapter (`auth`
    says which credential it needs).
    """

    plugin:      str
    plugin_name: str
    kind:        Literal['report_format', 'importer', 'renderer', 'service_adapter']
    id:          str
    label:       str
    extension:   Optional[str] = None
    media_type:  Optional[str] = None
    extensions:  List[str] = Field(default_factory=list)
    media_types: List[str] = Field(default_factory=list)
    auth:        Optional[str] = None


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
    signed_by:        Optional[str] = None
    signer_key:       Optional[str] = None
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


class PublisherCreate(BaseModel):
    """
    A publisher to trust: a name and the base64 Ed25519 public key.
    """

    name:       str = Field(min_length=1, max_length=80)
    public_key: str = Field(min_length=40, max_length=64)


class PublisherRead(BaseModel):
    """
    A trusted publisher.
    """

    id:          int
    name:        str
    fingerprint: str
    public_key:  str
    added_at:    UTCDateTime


class PluginPolicy(BaseModel):
    """
    Whether only packages signed by a trusted publisher are installed.
    """

    require_signed: bool = False


class CatalogCreate(BaseModel):
    """
    A catalog to add, by its https address.
    """

    url: str = Field(min_length=9, max_length=500)


class CatalogEntryRead(BaseModel):
    """
    A plugin release in a catalog, with trust indicators Phantom computed:
    `signed_by` is the trusted publisher whose key verifies the entry's
    signature (null when unsigned or signed by a key not trusted),
    `installed_version` the version installed here.
    """

    id:                str
    name:              str
    version:           str
    description:       str = ''
    license:           str
    source:            str
    publisher:         str
    security:          str
    permissions:       List[Permission] = Field(default_factory=list)
    package:           str
    sha256:            str
    signature:         Optional[str] = None
    signed_by:         Optional[str] = None
    installed_version: Optional[str] = None


class CatalogRead(BaseModel):
    """
    A catalog and its entries as last read.
    """

    id:         int
    name:       str
    url:        str
    fetched_at: Optional[UTCDateTime] = None
    error:      Optional[str] = None
    entries:    List[CatalogEntryRead]


class CatalogInstall(BaseModel):
    """
    The plugin to install from a catalog.
    """

    plugin_id: str = Field(min_length=2, max_length=60)
