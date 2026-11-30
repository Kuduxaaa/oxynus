"""
Passive data providers (`docs/guides/assets.md`, "Passive providers").
"""

from typing import Annotated, Optional

from pydantic import BaseModel, StringConstraints

from app.schemas.common import Schema


class ProviderRead(BaseModel):
    """
    A provider: whether it needs a key and has one (the key itself is
    never returned), and today's lookups against its daily quota.
    """

    name:        str
    title:       str
    needs_key:   bool
    configured:  bool
    used_today:  int
    daily_limit: int


class ProviderKey(Schema):
    """
    A provider's API key; null forgets it.
    """

    key: Optional[Annotated[str, StringConstraints(min_length=8, max_length=200, strip_whitespace=True)]] = None


class ProviderLookup(Schema):
    """
    Ask one provider about an in-scope domain.
    """

    provider: Annotated[str, StringConstraints(min_length=1, max_length=32)]
    domain:   Annotated[str, StringConstraints(min_length=3, max_length=253, strip_whitespace=True)]
