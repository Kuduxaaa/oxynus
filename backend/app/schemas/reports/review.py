"""
Review schemas: reviewer comments, snapshots, validation and renderings.
"""

from typing import Any, Dict, List, Optional

from pydantic import Field

from app.core.reports.kinds import RenderFormat, ReportStatus, ReportView
from app.schemas.common import ReadSchema, Schema, UTCDateTime
from app.schemas.reports.fields import CommentBody, MetaText


class CommentCreate(Schema):
    """
    A reviewer comment on the report, or on one section.
    """

    body:       CommentBody
    section_id: Optional[int] = None


class CommentUpdate(Schema):
    """
    Changes to a comment: its text, or resolving / reopening it.
    """

    body:     Optional[CommentBody] = None
    resolved: Optional[bool] = None


class CommentRead(ReadSchema):
    """
    A reviewer comment.
    """

    id:          int
    report_id:   int
    section_id:  Optional[int] = None
    author:      str
    body:        str
    resolved:    bool
    resolved_at: Optional[UTCDateTime] = None
    created_at:  Optional[UTCDateTime] = None
    updated_at:  Optional[UTCDateTime] = None


class SnapshotCreate(Schema):
    """
    Freeze the report as it renders now, with an optional label.
    """

    label: Optional[MetaText] = None


class SnapshotSummary(ReadSchema):
    """
    A snapshot without its document and Markdown.
    """

    id:          int
    report_id:   int
    number:      int
    reason:      str
    label:       Optional[str] = None
    status:      ReportStatus
    title:       str
    checksum:    str
    size:        int
    finding_ids: List[int] = Field(default_factory=list)
    actor:       str
    created_at:  Optional[UTCDateTime] = None


class SnapshotRead(SnapshotSummary):
    """
    A snapshot with its technical Markdown.
    """

    markdown: str


class IssueRead(ReadSchema):
    """
    One validation problem.
    """

    level:      str
    code:       str
    message:    str
    section_id: Optional[int] = None
    details:    Dict[str, Any] = Field(default_factory=dict)


class ValidationRead(ReadSchema):
    """
    The result of checking a report: errors block export and
    finalising, warnings do not.
    """

    ok:       bool
    errors:   List[IssueRead]
    warnings: List[IssueRead]


class RenderRead(ReadSchema):
    """
    A preview rendering, as written (exports apply the redaction policy).
    """

    format:   RenderFormat
    view:     ReportView
    content:  str
    checksum: str
    size:     int


class StatusEventRead(ReadSchema):
    """
    One move of a report through review.
    """

    id:          int
    report_id:   int
    from_status: str
    to_status:   str
    actor:       str
    forced:      bool
    note:        Optional[str] = None
    created_at:  Optional[UTCDateTime] = None
