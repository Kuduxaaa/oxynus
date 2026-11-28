"""
What a write is about and what it did: the source record of a piece of
evidence, the writer's counts, and bounded observation details.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from app.core.assets.limits import MAX_DETAIL_CHARS
from app.core.assets.types import SourceKind


@dataclass(frozen=True)
class Source:
    """
    The record a piece of evidence came from.

    Attributes:
        kind: Source kind.
        ref: Record id as text, unique per source kind.
        source_id: Numeric id of the record, when it has one.
        observed_at: When the record saw it.
    """

    kind:        SourceKind
    ref:         str
    source_id:   Optional[int]
    observed_at: datetime


@dataclass
class WriteStats:
    """
    What a write did.
    """

    created:           Dict[str, int] = field(default_factory=dict)
    created_ids:       List[int] = field(default_factory=list)
    observed:          int = 0
    relations_created: int = 0
    restored:          int = 0
    skipped_limit:     int = 0
    touched:           Set[int] = field(default_factory=set)


def clean(details: Dict[str, Any]) -> Dict[str, Any]:
    """
    Details without empty values, text bounded.
    """

    return {key: value[:MAX_DETAIL_CHARS] if isinstance(value, str) else value for key, value in details.items() if value not in (None, '', [])}
