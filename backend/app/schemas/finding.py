"""
Finding schemas.
"""

from typing import Annotated, Any, Dict, List, Literal, Optional

from pydantic import Field, StringConstraints

from app.models import FindingStatus, Severity
from app.schemas.common import LongText, ReadSchema, Schema, UTCDateTime


Title = Annotated[str, StringConstraints(min_length=1, max_length=500)]

ShortCode = Annotated[str, StringConstraints(max_length=50)]

CvssVector = Annotated[str, StringConstraints(min_length=1, max_length=200, strip_whitespace=True)]

CvssScore = Annotated[str, StringConstraints(max_length=10)]

Assignee = Annotated[str, StringConstraints(max_length=80, strip_whitespace=True)]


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
    cvss_score:         Optional[CvssScore] = None
    cvss_vector:        Optional[CvssVector] = None
    cwe_id:             Optional[ShortCode] = None
    cve_id:             Optional[ShortCode] = None
    severity_rationale: Optional[LongText] = None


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
    cvss_vector:   Optional[CvssVector] = None
    cvss_score:    Optional[CvssScore] = None
    severity_rationale: Optional[LongText] = None
    assignee:      Optional[Assignee] = None


class FindingBatch(Schema):
    """
    One status, severity or assignee for many findings of a vault. An
    empty or null `assignee`, when sent, unassigns them.
    """

    ids:      List[int] = Field(min_length=1, max_length=500)
    status:   Optional[FindingStatus] = None
    severity: Optional[Severity] = None
    assignee: Optional[Assignee] = None


class FindingBatchResult(ReadSchema):
    updated: int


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
    cvss_vector:        Optional[str] = None
    cvss_version:       Optional[Literal['3.1', '4.0']] = None
    cvss_source:        Optional[Literal['computed', 'provided']] = None
    severity_rationale: Optional[str] = None
    assignee:           Optional[str] = None
    is_duplicate:       bool = False
    duplicate_of_id:    Optional[int] = None
    cwe_id:             Optional[str] = None
    cve_id:             Optional[str] = None
    bounty_amount:      Optional[int] = None
    reported_at:        Optional[UTCDateTime] = None
    created_at:         Optional[UTCDateTime] = None
    updated_at:         Optional[UTCDateTime] = None


class FindingEventRead(ReadSchema):
    """
    One change of a finding: which field, the values before and after
    (a rationale is cut to 500 characters here), who made it and when.
    """

    id:         int
    finding_id: int
    field:      Literal['status', 'severity', 'cvss', 'rationale', 'assignee', 'duplicate']
    before:     Optional[str] = None
    after:      Optional[str] = None
    actor:      str
    created_at: Optional[UTCDateTime] = None


class FindingMerge(Schema):
    """
    The finding this one duplicates.
    """

    into_id: int


class DuplicateGroup(ReadSchema):
    """
    Findings that share a duplicate key and are not merged yet: why, the
    oldest (the suggested primary) and every member, oldest first.
    """

    key:        str
    reason:     str
    primary_id: int
    findings:   List[FindingRead]
