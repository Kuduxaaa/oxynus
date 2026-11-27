"""
Finding schemas.
"""

from typing import Annotated, Any, Dict, Optional

from pydantic import Field, StringConstraints

from app.models import FindingStatus, Severity
from app.schemas.common import LongText, ReadSchema, Schema, UTCDateTime


Title = Annotated[str, StringConstraints(min_length=1, max_length=500)]

ShortCode = Annotated[str, StringConstraints(max_length=50)]


class FindingCreate(Schema):
    """
    Payload for recording a finding manually.
    """

    target_id:          int
    title:              Title
    severity:           Severity = Severity.INFO
    description:        Optional[LongText] = None
    affected_url:       Optional[LongText] = None
    affected_parameter: Optional[Annotated[str, StringConstraints(max_length=255)]] = None
    poc:                Optional[LongText] = None
    remediation:        Optional[LongText] = None
    cvss_score:         Optional[Annotated[str, StringConstraints(max_length=10)]] = None
    cwe_id:             Optional[ShortCode] = None
    cve_id:             Optional[ShortCode] = None


class FindingUpdate(Schema):
    """
    Payload for triaging or editing a finding; omitted fields are unchanged.
    """

    status:        Optional[FindingStatus] = None
    severity:      Optional[Severity] = None
    title:         Optional[Title] = None
    description:   Optional[LongText] = None
    remediation:   Optional[LongText] = None
    poc:           Optional[LongText] = None
    bounty_amount: Optional[int] = Field(default=None, ge=0)


class FindingRead(ReadSchema):
    """
    Finding as returned by the API.
    """

    id:                 int
    target_id:          int
    target_identifier:  Optional[str] = None
    scan_id:            Optional[int] = None
    signature_id:       Optional[int] = None
    title:              str
    severity:           Severity
    status:             FindingStatus
    description:        Optional[str] = None
    affected_url:       Optional[str] = None
    affected_parameter: Optional[str] = None
    poc:                Optional[str] = None
    remediation:        Optional[str] = None
    evidence:           Optional[Dict[str, Any]] = None
    cvss_score:         Optional[str] = None
    cwe_id:             Optional[str] = None
    cve_id:             Optional[str] = None
    bounty_amount:      Optional[int] = None
    reported_at:        Optional[UTCDateTime] = None
    created_at:         Optional[UTCDateTime] = None
    updated_at:         Optional[UTCDateTime] = None
