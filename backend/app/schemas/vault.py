"""
Vault schemas.
"""

from typing import Dict, List, Optional

from pydantic import Field, HttpUrl

from app.models import PlatformType
from app.schemas.common import HostPattern, Name, ReadSchema, Schema, UTCDateTime


class ScopeRules(Schema):
    """
    In/out scope patterns of a vault.
    """

    include: List[HostPattern] = Field(default_factory=list, alias='in', max_length=500)
    exclude: List[HostPattern] = Field(default_factory=list, alias='out', max_length=500)

    def to_rules(self) -> Dict[str, List[str]]:
        """
        Convert to the JSON shape stored on the vault.

        Returns:
            Dictionary with "in" and "out" lists.
        """

        return {'in': list(self.include), 'out': list(self.exclude)}


class VaultCreate(Schema):
    """
    Payload for creating a vault.
    """

    name:          Name
    platform:      PlatformType = PlatformType.CUSTOM
    target_domain: HostPattern
    program_url:   Optional[HttpUrl] = None
    scope_rules:   Optional[ScopeRules] = None


class VaultUpdate(Schema):
    """
    Payload for updating a vault; omitted fields are left unchanged.
    """

    name:          Optional[Name] = None
    platform:      Optional[PlatformType] = None
    target_domain: Optional[HostPattern] = None
    program_url:   Optional[HttpUrl] = None
    scope_rules:   Optional[ScopeRules] = None


class VaultStats(ReadSchema):
    """
    Aggregated counters for a vault.
    """

    targets:       int
    findings:      int
    by_severity:   Dict[str, int]
    active_scans:  int
    last_activity: Optional[UTCDateTime] = None


class VaultRead(ReadSchema):
    """
    Vault as returned by the API.
    """

    id:            int
    name:          str
    platform:      PlatformType
    target_domain: str
    program_url:   Optional[str] = None
    scope_rules:   Dict[str, List[str]]
    created_at:    Optional[UTCDateTime] = None
    updated_at:    Optional[UTCDateTime] = None
    stats:         Optional[VaultStats] = None
