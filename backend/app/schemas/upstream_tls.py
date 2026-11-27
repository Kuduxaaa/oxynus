"""
Upstream TLS verification settings schemas.
"""

from typing import Annotated, List, Optional

from pydantic import Field, StringConstraints, field_validator

from app.core.tls import MAX_INSECURE_HOSTS, normalize_pattern
from app.schemas.common import ReadSchema, Schema


HostPattern = Annotated[str, StringConstraints(min_length=1, max_length=255)]


class UpstreamTLSUpdate(Schema):
    """
    Full replacement of the upstream TLS settings.

    Fields left out take their default, so a PUT never widens an exception
    by accident: `allow_insecure` falls back to false.

    Attributes:
        allow_insecure: Skip certificate verification for every host.
        insecure_hosts: Exact hosts or `*.` suffix patterns that skip
            verification.
        ca_bundle: PEM file on the backend host with extra trusted CAs, in
            addition to the system store.
    """

    allow_insecure: bool              = False
    insecure_hosts: List[HostPattern] = Field(default_factory=list, max_length=MAX_INSECURE_HOSTS)
    ca_bundle:      Optional[str]     = Field(default=None, max_length=4096)

    @field_validator('insecure_hosts')
    @classmethod
    def _canonical_hosts(cls, value: List[str]) -> List[str]:
        """
        Validate every pattern and return canonical, de-duplicated patterns.

        Args:
            value: Raw patterns.

        Returns:
            Canonical patterns in their original order.

        Raises:
            ValueError: With the index and reason of an invalid pattern.
        """

        canonical: List[str] = []

        for index, pattern in enumerate(value):
            try:
                normalized = normalize_pattern(pattern)

            except ValueError as error:
                raise ValueError(f'insecure_hosts[{index}]: {error}') from error

            if normalized not in canonical:
                canonical.append(normalized)

        return canonical


class UpstreamTLSSettings(ReadSchema):
    """
    Upstream TLS settings in effect for the proxy, replay and scans.

    Attributes:
        allow_insecure: Every host skips verification.
        insecure_hosts: Canonical patterns that skip verification.
        ca_bundle: Extra trusted CA file, or None.
        verify_default: Hosts without an exception are verified (false
            only while `allow_insecure` is on).
    """

    allow_insecure: bool
    insecure_hosts: List[str]
    ca_bundle:      Optional[str] = None
    verify_default: bool
