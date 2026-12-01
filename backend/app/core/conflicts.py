"""
Edit conflicts: whether the stored version moved on since an edit began
(`docs/guides/notes.md`, Edit conflicts).
"""

from datetime import datetime, timezone
from typing import Optional


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def changed_since(current: Optional[datetime], base: datetime) -> bool:
    """
    Whether a stored time differs from the one an edit started from,
    compared in UTC to the millisecond.
    """

    if current is None:
        return False

    return abs((utc(current) - utc(base)).total_seconds()) >= 0.001
