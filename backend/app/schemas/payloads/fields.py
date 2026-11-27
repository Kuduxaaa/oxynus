"""
Field types shared by the payload schemas.
"""

import re

from typing import Annotated, List, Optional

from pydantic import AfterValidator, ConfigDict, Field, StringConstraints

from app.core.payloads.limits import (
    MAX_CATEGORY_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    MAX_NAME_LENGTH,
    MAX_TAG_LENGTH,
    MAX_TAGS,
)
from app.schemas.common import Schema


TAG_PATTERN = re.compile(r'^[a-z0-9][a-z0-9._:/+-]*$')


class RawSchema(Schema):
    """
    Request schema whose strings are kept exactly as sent.

    Payload values are data: leading and trailing whitespace, line breaks
    and control characters are part of the value, so the usual trimming of
    request strings is turned off.
    """

    model_config = ConfigDict(
        extra                = 'forbid',
        str_strip_whitespace = False,
    )


def _tag(value: str) -> str:
    """
    Normalise and check a tag.

    Args:
        value: Tag as sent.

    Returns:
        The lower-cased tag.

    Raises:
        ValueError: The tag has characters a tag cannot have.
    """

    tag = value.strip().lower()

    if not TAG_PATTERN.match(tag):
        raise ValueError(f'"{value}" is not a valid tag (letters, digits and . _ : / + -)')

    return tag


def _unique(tags: List[str]) -> List[str]:
    """
    Drop repeated tags, keeping the first occurrence.
    """

    return list(dict.fromkeys(tags))


def _category(value: str) -> Optional[str]:
    """
    Normalise a category; an empty one means none.
    """

    category = value.strip().lower()

    return category or None


Tag = Annotated[str, StringConstraints(min_length=1, max_length=MAX_TAG_LENGTH), AfterValidator(_tag)]

Tags = Annotated[List[Tag], Field(max_length=MAX_TAGS), AfterValidator(_unique)]

Category = Annotated[str, StringConstraints(max_length=MAX_CATEGORY_LENGTH), AfterValidator(_category)]

CollectionName = Annotated[str, StringConstraints(min_length=1, max_length=MAX_NAME_LENGTH)]

Description = Annotated[str, StringConstraints(max_length=MAX_DESCRIPTION_LENGTH)]
