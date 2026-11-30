"""
Type-specific facts merged from new evidence.

Facts an asset already has are kept; new keys are added. Endpoint
parameter names and technology versions accumulate as bounded lists in
first-seen order.
"""

from typing import Any, Dict, List

from app.core.assets.drafts import AssetDraft
from app.core.assets.limits import MAX_PARAMETERS_PER_ENDPOINT, MAX_VERSIONS_PER_TECHNOLOGY
from app.core.assets.types import AssetType


def union(current: List[Any], new: List[Any], limit: int) -> List[Any]:
    """
    `current` followed by the values of `new` it lacks, at most `limit`.
    """

    merged = list(current)

    for value in new:
        if len(merged) >= limit:
            break

        if value not in merged:
            merged.append(value)

    return merged


LATEST = ('product',)
"""
Attributes where the newest observation wins (a service's product and
version change when it is upgraded); others keep their first value.
"""


def merge_attributes(kind: AssetType, current: Dict[str, Any], draft: AssetDraft) -> Dict[str, Any]:
    """
    An asset's attributes with a draft's facts merged in.

    Args:
        kind: Asset type.
        current: Stored attributes.
        draft: New evidence.

    Returns:
        A new attributes dict (JSON columns are replaced, never mutated).
    """

    merged = dict(current)

    for key, value in draft.attributes.items():
        if key == 'parameters':
            merged['parameters'] = union(merged.get('parameters') or [], value or [], MAX_PARAMETERS_PER_ENDPOINT)

        elif key in LATEST and value not in (None, '', []):
            merged[key] = value

        elif key not in merged and value not in (None, '', []):
            merged[key] = value

    version = draft.details.get('version') if kind == AssetType.TECHNOLOGY else None

    if version:
        merged['versions'] = union(merged.get('versions') or [], [str(version)[:40]], MAX_VERSIONS_PER_TECHNOLOGY)

    return merged
