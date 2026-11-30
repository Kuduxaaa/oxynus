"""
Kept versions of a report section (`docs/guides/reports.md`, "Section
history").
"""

from typing import Optional

from app.schemas.common import ReadSchema, UTCDateTime


class RevisionRead(ReadSchema):
    """
    One kept version: the title and body the section had, who wrote that
    version (`written_at`, when it was written) and when it was replaced
    (`created_at`).
    """

    id:         int
    report_id:  int
    section_id: int
    title:      str
    body:       str
    actor:      str
    written_at: Optional[UTCDateTime] = None
    created_at: Optional[UTCDateTime] = None
