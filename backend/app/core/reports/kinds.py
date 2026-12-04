"""
The vocabulary of a report: templates, lifecycle status, views and
section kinds.

Every value is stored as its string, so the database needs no enum types
and a new kind is a code change only.
"""

import enum

from typing import Dict, FrozenSet


class ReportTemplate(str, enum.Enum):
    """
    The built-in report templates (`app.core.reports.templates`).
    """

    BUG_BOUNTY = 'bug_bounty'
    PENTEST    = 'pentest'
    EXECUTIVE  = 'executive'
    CUSTOM     = 'custom'


class ReportStatus(str, enum.Enum):
    """
    Where a report is in its review.

    A `final` report is locked: its content cannot change until a user
    reopens it, which moves it back to `draft`.
    """

    DRAFT     = 'draft'
    IN_REVIEW = 'in_review'
    FINAL     = 'final'


class ReportView(str, enum.Enum):
    """
    Who a rendering is for.

    `executive` keeps the summary and the severity tables only;
    `technical` renders every included section.
    """

    TECHNICAL = 'technical'
    EXECUTIVE = 'executive'


class SectionKind(str, enum.Enum):
    """
    What a section holds.

    `finding` sections show one finding's fields live; `findings`,
    `evidence`, `retest` and `appendix` add generated tables and lists
    after their Markdown body.
    """

    SUMMARY     = 'summary'
    SCOPE       = 'scope'
    METHODOLOGY = 'methodology'
    FINDINGS    = 'findings'
    FINDING     = 'finding'
    EVIDENCE    = 'evidence'
    IMPACT      = 'impact'
    LIMITATIONS = 'limitations'
    REMEDIATION = 'remediation'
    APPENDIX    = 'appendix'
    RETEST      = 'retest'
    CUSTOM      = 'custom'


class RenderFormat(str, enum.Enum):
    """
    Formats a report renders to. PDF is printed by the interface from
    the HTML page; DOCX is built from the Markdown and is a download only
    (`docs/guides/reports.md`).
    """

    MARKDOWN = 'markdown'
    HTML     = 'html'
    DOCX     = 'docx'


EXECUTIVE_KINDS: FrozenSet[SectionKind] = frozenset({SectionKind.SUMMARY, SectionKind.FINDINGS})
"""
The sections an executive view keeps.
"""

TRANSITIONS: Dict[ReportStatus, FrozenSet[ReportStatus]] = {
    ReportStatus.DRAFT:     frozenset({ReportStatus.IN_REVIEW}),
    ReportStatus.IN_REVIEW: frozenset({ReportStatus.DRAFT, ReportStatus.FINAL}),
    ReportStatus.FINAL:     frozenset({ReportStatus.DRAFT}),
}
"""
Allowed status changes. A report becomes final only from review, and a
final report only goes back to draft (reopen).
"""


def can_move(current: ReportStatus, wanted: ReportStatus) -> bool:
    """
    Whether a report may move from one status to another.

    Args:
        current: Status now.
        wanted: Requested status.

    Returns:
        True when the transition is allowed.
    """

    return wanted in TRANSITIONS[current]
