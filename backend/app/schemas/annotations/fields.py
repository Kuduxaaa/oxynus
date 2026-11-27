"""
Field types shared by the annotation schemas.
"""

import json
import re

from typing import Annotated, Any, List, Optional

from pydantic import AfterValidator, Field, StringConstraints

from app.core.annotations.limits import (
    MAX_BATCH_IDS,
    MAX_COLUMNS_BYTES,
    MAX_NOTE_LENGTH,
    MAX_TAG_NAME_LENGTH,
    MAX_TAGS_PER_ANNOTATION,
    MAX_VIEW_NAME_LENGTH,
)


LABEL_PATTERN = re.compile(r'^[^\x00-\x1f\x7f,]+$')


def _label(value: str) -> str:
    """
    Check a tag or view name: no control characters and no commas, so
    names can be listed comma-separated without ambiguity.

    Args:
        value: Name as sent (already trimmed).

    Returns:
        The name.

    Raises:
        ValueError: The name has a character a name cannot have.
    """

    if not LABEL_PATTERN.match(value):
        raise ValueError('Names cannot contain control characters or commas')

    return value


def _unique(ids: List[int]) -> List[int]:
    """
    Drop repeated ids, keeping the first occurrence.
    """

    return list(dict.fromkeys(ids))


def _note(value: Optional[str]) -> Optional[str]:
    """
    An empty note means no note.
    """

    return value or None


def _columns(value: Any) -> Any:
    """
    Bound the size of a column layout.

    Raises:
        ValueError: The layout is larger than the limit.
    """

    if value is not None and len(json.dumps(value, separators=(',', ':'))) > MAX_COLUMNS_BYTES:
        raise ValueError(f'The column layout is larger than {MAX_COLUMNS_BYTES:,} bytes')

    return value


ObjectId = Annotated[int, Field(ge=1)]

TagName = Annotated[str, StringConstraints(min_length=1, max_length=MAX_TAG_NAME_LENGTH), AfterValidator(_label)]

ViewName = Annotated[str, StringConstraints(min_length=1, max_length=MAX_VIEW_NAME_LENGTH), AfterValidator(_label)]

Note = Annotated[Optional[Annotated[str, StringConstraints(max_length=MAX_NOTE_LENGTH)]], AfterValidator(_note)]

TagIds = Annotated[List[ObjectId], Field(max_length=MAX_TAGS_PER_ANNOTATION), AfterValidator(_unique)]

BatchIds = Annotated[List[ObjectId], Field(min_length=1, max_length=MAX_BATCH_IDS), AfterValidator(_unique)]

Columns = Annotated[Optional[Any], AfterValidator(_columns)]
