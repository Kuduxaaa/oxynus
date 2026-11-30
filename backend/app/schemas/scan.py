"""
Scan schemas.
"""

from typing import Annotated, Any, Dict, List, Optional

from pydantic import BaseModel, Field, StringConstraints

from app.models import ScanStatus, ScanType, Severity
from app.schemas.common import ReadSchema, Schema, UTCDateTime


EngineName = Annotated[str, StringConstraints(min_length=1, max_length=64, pattern=r'^[a-z][a-z0-9_]*$')]

HeaderName = Annotated[str, StringConstraints(min_length=1, max_length=256, pattern=r'^[A-Za-z0-9!#$%&\'*+.^_`|~-]+$')]

HeaderValue = Annotated[str, StringConstraints(max_length=8192)]


class CrawlOptions(Schema):
    """
    Options for the crawler engine.
    """

    depth:     int = Field(default=3, ge=0, le=10)
    max_pages: int = Field(default=100, ge=1, le=5000)


class SignatureOptions(Schema):
    """
    Which signatures the signature engine runs; empty lists mean all active.
    """

    ids:        List[Annotated[str, StringConstraints(max_length=100)]] = Field(default_factory=list, max_length=1000)
    tags:       List[Annotated[str, StringConstraints(max_length=100)]] = Field(default_factory=list, max_length=100)
    severities: List[Severity] = Field(default_factory=list)


class HttpOptions(Schema):
    """
    HTTP behaviour shared by all engines in a scan.
    """

    concurrency:      int = Field(default=10, ge=1, le=200)
    timeout:          int = Field(default=15, ge=1, le=300)
    follow_redirects: bool = False
    record_history:   bool = False
    headers:          Dict[HeaderName, HeaderValue] = Field(default_factory=dict, max_length=50)


class ScanConfig(Schema):
    """
    Full configuration of a scan pipeline.
    """

    engines:    List[EngineName] = Field(default_factory=lambda: ['crawler', 'signature'], min_length=1, max_length=20)
    crawl:      CrawlOptions = Field(default_factory=CrawlOptions)
    signatures: SignatureOptions = Field(default_factory=SignatureOptions)
    http:       HttpOptions = Field(default_factory=HttpOptions)


class ScanCreate(Schema):
    """
    Payload for starting a scan.
    """

    target_id: int
    url:       Optional[Annotated[str, StringConstraints(max_length=2048)]] = None
    config:    ScanConfig = Field(default_factory=ScanConfig)


class ScanRead(ReadSchema):
    """
    Scan as returned by the API.
    """

    id:                int
    target_id:         int
    target_identifier: Optional[str] = None
    scan_type:         ScanType
    status:            ScanStatus
    config:            Dict[str, Any] = Field(default_factory=dict)
    result_summary:    Dict[str, Any] = Field(default_factory=dict)
    error_message:     Optional[str] = None
    findings_count:    int = 0
    started_at:        Optional[UTCDateTime] = None
    completed_at:      Optional[UTCDateTime] = None
    duration_seconds:  Optional[int] = None
    created_at:        Optional[UTCDateTime] = None

    @classmethod
    def from_entity(cls, scan: Any) -> 'ScanRead':
        """
        Build the representation of a scan whose target is loaded.

        The stored log is omitted from `result_summary`; it is served by the
        scan detail endpoint instead.

        Args:
            scan: Scan entity.

        Returns:
            API representation.
        """

        summary = {key: value for key, value in (scan.result_summary or {}).items() if key != 'log'}
        identifier = scan.target.identifier if scan.target is not None else None

        return cls.model_validate(scan).model_copy(update={
            'result_summary':    summary,
            'target_identifier': identifier,
        })


class ScanLogLine(ReadSchema):
    """
    One line of a scan's activity log.
    """

    ts:    float
    level: str
    text:  str


class ScanDetail(ScanRead):
    """
    Scan with its activity log and live progress.
    """

    log:      List[ScanLogLine] = Field(default_factory=list)
    progress: Dict[str, Any] = Field(default_factory=dict)


class EngineInfo(ReadSchema):
    """
    A scan engine available in this installation.
    """

    name:        str
    title:       str
    description: str
    consumes:    List[str]
    produces:    List[str]


class ComparedIssue(BaseModel):
    title:      Optional[str] = None
    severity:   Optional[str] = None
    url:        Optional[str] = None
    finding_id: Optional[int] = None


class ScanComparison(BaseModel):
    """
    What a scan observed against another scan of the same target: issues
    new in it, still present, and no longer observed.
    """

    scan_id:    int
    other_id:   Optional[int] = None
    new:        List[ComparedIssue] = Field(default_factory=list)
    persisting: List[ComparedIssue] = Field(default_factory=list)
    gone:       List[ComparedIssue] = Field(default_factory=list)
