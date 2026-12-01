"""
Remediation deadlines and risk acceptance (`docs/guides/findings.md`,
Remediation).

A finding that is validated or reported gets a remediation due date from
its severity, unless one is already set: 7 days for critical, 30 for
high, 90 for medium and 180 for low; informational findings get none.
The date can be changed by hand. A finding is overdue past its due date
while it is open and no risk acceptance is in force.

A risk acceptance is an exception: a reason, who approved it, and an
expiry no more than a year away. It stops the finding counting as
overdue until it expires, and it is recorded in the finding's history.
"""

from datetime import date, timedelta
from typing import Optional

from app.models import FindingStatus, Severity


SLA_DAYS = {
    Severity.CRITICAL: 7,
    Severity.HIGH:     30,
    Severity.MEDIUM:   90,
    Severity.LOW:      180,
}

CLOSED = frozenset({FindingStatus.RESOLVED, FindingStatus.DUPLICATE, FindingStatus.FALSE_POSITIVE, FindingStatus.WONT_FIX})

STARTS_CLOCK = frozenset({FindingStatus.VALIDATED, FindingStatus.REPORTED})

MAX_ACCEPTANCE_DAYS = 365


def due_for(severity: Severity, today: date) -> Optional[date]:
    """
    The due date a finding of this severity gets today.
    """

    days = SLA_DAYS.get(Severity(severity))

    return today + timedelta(days=days) if days else None


def acceptance_active(until: Optional[date], today: date) -> bool:
    """
    Whether a risk acceptance is in force.
    """

    return until is not None and until >= today


def overdue(status: FindingStatus, due: Optional[date], accepted_until: Optional[date], today: date) -> bool:
    """
    Whether an open finding is past its due date without an acceptance.
    """

    if due is None or FindingStatus(status) in CLOSED or acceptance_active(accepted_until, today):
        return False

    return due < today
