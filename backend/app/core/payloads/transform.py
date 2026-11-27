"""
Explicit transformations of payload values.

Values are kept exactly as given unless the user asks for one of these:
trim surrounding whitespace, drop empty values, or remove duplicates
(the first occurrence wins, so the order of the rest is unchanged).
Statistics are reported whether or not a transformation is applied, so a
preview can show what an option would change.
"""

import hashlib

from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Set


@dataclass(frozen=True)
class TransformOptions:
    """
    Transformations to apply.

    Attributes:
        trim: Strip leading and trailing whitespace from every value.
        drop_empty: Remove values that are empty (after trimming, if on).
        dedupe: Keep only the first occurrence of each value.
    """

    trim:       bool = False
    drop_empty: bool = False
    dedupe:     bool = False

    @property
    def active(self) -> bool:
        """
        Whether any transformation is requested.
        """

        return self.trim or self.drop_empty or self.dedupe


@dataclass
class Transformed:
    """
    Values after transformation, with what changed.

    Attributes:
        values: Resulting values in order.
        parsed: Number of values before transformation.
        empties: Empty values seen (after trimming, if on).
        duplicates: Values that repeat an earlier value.
        trimmed: Values that trimming changed.
        dropped_empty: Empty values removed.
        dropped_duplicates: Duplicates removed.
    """

    values:             List[str] = field(default_factory=list)
    parsed:             int = 0
    empties:            int = 0
    duplicates:         int = 0
    trimmed:            int = 0
    dropped_empty:      int = 0
    dropped_duplicates: int = 0


def fingerprint(value: str) -> bytes:
    """
    Compact identity of a value, for duplicate detection over large sets.

    Args:
        value: Payload value.

    Returns:
        16-byte digest.
    """

    return hashlib.blake2b(value.encode('utf-8', 'surrogatepass'), digest_size=16).digest()


@dataclass(frozen=True)
class Decision:
    """
    What the options do to one value.

    Attributes:
        value: The value to keep, or None when it is removed.
        trimmed: Trimming changed the value.
        empty: The value is empty (after trimming, if on).
        duplicate: The value repeats an earlier one.
    """

    value:     Optional[str]
    trimmed:   bool = False
    empty:     bool = False
    duplicate: bool = False


def decide(value: str, options: TransformOptions, seen: Set[bytes]) -> Decision:
    """
    Apply the options to one value, in order.

    Args:
        value: Value as stored or parsed.
        options: Transformations to apply.
        seen: Fingerprints of the values kept so far; updated in place.

    Returns:
        The decision for this value.
    """

    trimmed = False

    if options.trim:
        stripped = value.strip()
        trimmed = stripped != value
        value = stripped

    empty = value == ''

    if empty and options.drop_empty:
        return Decision(None, trimmed, empty)

    digest = fingerprint(value)
    duplicate = digest in seen

    if duplicate and options.dedupe:
        return Decision(None, trimmed, empty, duplicate)

    seen.add(digest)

    return Decision(value, trimmed, empty, duplicate)


def transform(
    values:  Iterable[str],
    options: TransformOptions,
    seen:    Optional[Set[bytes]] = None,
) -> Transformed:
    """
    Apply the requested transformations.

    Args:
        values: Values in order.
        options: Transformations to apply.
        seen: Fingerprints already present (for example the values a
            collection holds); updated in place.

    Returns:
        The transformed values and statistics.
    """

    result = Transformed()
    known = seen if seen is not None else set()

    for value in values:
        decision = decide(value, options, known)

        result.parsed += 1
        result.trimmed += decision.trimmed
        result.empties += decision.empty
        result.duplicates += decision.duplicate

        if decision.value is not None:
            result.values.append(decision.value)

        elif decision.empty and options.drop_empty:
            result.dropped_empty += 1

        else:
            result.dropped_duplicates += 1

    return result
