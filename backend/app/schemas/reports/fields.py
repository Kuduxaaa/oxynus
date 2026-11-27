"""
Field types shared by the report schemas.
"""

import re

from datetime import date
from typing import Annotated, List, Optional

from pydantic import AfterValidator, Field, StringConstraints

from app.core.reports.limits import MAX_COMMENT_CHARS, MAX_FOOTER_CHARS, MAX_META_CHARS, MAX_SECTION_BODY_BYTES, MAX_TITLE_CHARS
from app.schemas.common import Schema


ONE_LINE = re.compile(r'^[^\x00-\x1f\x7f]*$')


def _one_line(value: str) -> str:
    """
    Check a one-line value: no control characters or line breaks.

    Raises:
        ValueError: The value has a control character.
    """

    if not ONE_LINE.match(value):
        raise ValueError('This value is one line without control characters')

    return value


def _unique(ids: List[int]) -> List[int]:
    """
    Drop repeated ids, keeping the first occurrence.
    """

    return list(dict.fromkeys(ids))


ReportTitle = Annotated[str, StringConstraints(min_length=1, max_length=MAX_TITLE_CHARS), AfterValidator(_one_line)]

MetaText = Annotated[str, StringConstraints(max_length=MAX_META_CHARS), AfterValidator(_one_line)]

SectionBody = Annotated[str, StringConstraints(max_length=MAX_SECTION_BODY_BYTES, strip_whitespace=False)]
"""
Markdown kept exactly as written; the byte bound is checked by the
service, which also sees appended text.
"""

CommentBody = Annotated[str, StringConstraints(min_length=1, max_length=MAX_COMMENT_CHARS)]

AccentColor = Annotated[str, StringConstraints(pattern=r'^#[0-9a-fA-F]{6}$')]

UniqueIds = Annotated[List[int], AfterValidator(_unique)]


class Branding(Schema):
    """
    Organisation branding printed on the report: name in the header,
    accent colour (`#rrggbb`) and a footer line on every page.
    """

    org_name:     Optional[MetaText] = None
    accent_color: Optional[AccentColor] = None
    footer:       Optional[Annotated[str, StringConstraints(max_length=MAX_FOOTER_CHARS), AfterValidator(_one_line)]] = None


class ReportMeta(Schema):
    """
    Report details: who it is for and by, the testing window and the
    document version.
    """

    client:     Optional[MetaText] = None
    program:    Optional[MetaText] = None
    tester:     Optional[MetaText] = None
    start_date: Optional[date] = None
    end_date:   Optional[date] = None
    version:    Optional[Annotated[str, StringConstraints(max_length=32), AfterValidator(_one_line)]] = None


EvidenceIds = Annotated[UniqueIds, Field(max_length=20)]
