"""
Query parameters shared by the asset list, graph and export routes.
"""

from datetime import datetime
from typing import Annotated, List, Optional

from fastapi import Depends, Query

from app.core.assets.limits import MAX_SEARCH_CHARS
from app.repositories import AssetFilter
from app.schemas.assets.fields import Review, Scope, Source, TypeName


def asset_filter(
    type:         Annotated[Optional[List[TypeName]], Query(max_length=13, description='Asset types (repeat).')] = None,
    review:       Annotated[Optional[List[Review]], Query(max_length=3)] = None,
    scope:        Annotated[Optional[List[Scope]], Query(max_length=3)] = None,
    tag:          Annotated[Optional[List[int]], Query(max_length=32, description='Tag ids (any).')] = None,
    search:       Annotated[Optional[str], Query(max_length=MAX_SEARCH_CHARS)] = None,
    source:       Annotated[Optional[List[Source]], Query(max_length=9)] = None,
    seen_since:   Optional[datetime] = None,
    has_findings: Optional[bool] = None,
    active:       Optional[bool] = None,
    bookmarked:   Optional[bool] = None,
    host:         Annotated[Optional[str], Query(max_length=255)] = None,
) -> AssetFilter:
    """
    The filter a request's query selects.
    """

    return AssetFilter(
        types        = list(type or []),
        reviews      = list(review or []),
        scopes       = list(scope or []),
        tag_ids      = list(tag or []),
        search       = search or None,
        sources      = list(source or []),
        seen_since   = seen_since,
        has_findings = has_findings,
        active       = active,
        bookmarked   = bookmarked,
        host         = host.strip().lower() if host else None,
    )


Filter = Annotated[AssetFilter, Depends(asset_filter)]
