"""
Filters and ordering of file lists.
"""

from dataclasses import dataclass, field
from typing import Any, List, Optional

from sqlalchemy import exists, select

from app.models import VaultFile, file_tags


STATES = ('active', 'archived', 'trashed', 'all')

SORTS = ('name', 'updated', 'created', 'size', 'kind')


@dataclass
class FileFilter:
    """
    What a file list keeps and how it is ordered.

    Attributes:
        folder_ids: Only files of these folders (None: any folder).
        unfiled: Only files at the top level.
        state: `active` (neither archived nor trashed), `archived`,
            `trashed` or `all` (everything but the trash).
        kinds: Any of these kinds.
        tag_ids: Files carrying any of these tags.
        pinned: Only bookmarked (True) or other (False) files.
        quarantined: Only quarantined (True) or other (False) files.
        actor: Last written by `user` or `agent`.
        terms: Case-folded words that must each appear in the name.
        sort: `name`, `updated`, `created`, `size` or `kind`.
        descending: Reverse the order.
        offset: Rows skipped.
        limit: Most rows returned.
    """

    folder_ids:  Optional[List[int]] = None
    unfiled:     bool = False
    state:       str = 'active'
    kinds:       List[str] = field(default_factory=list)
    tag_ids:     List[int] = field(default_factory=list)
    pinned:      Optional[bool] = None
    quarantined: Optional[bool] = None
    actor:       Optional[str] = None
    terms:       List[str] = field(default_factory=list)
    sort:        str = 'name'
    descending:  bool = False
    offset:      int = 0
    limit:       int = 100


def state_conditions(state: str) -> List[Any]:
    """
    Conditions of a lifecycle state.
    """

    if state == 'trashed':
        return [VaultFile.trashed_at.is_not(None)]

    if state == 'archived':
        return [VaultFile.trashed_at.is_(None), VaultFile.archived_at.is_not(None)]

    if state == 'all':
        return [VaultFile.trashed_at.is_(None)]

    return [VaultFile.trashed_at.is_(None), VaultFile.archived_at.is_(None)]


def filter_conditions(vault_id: int, criteria: FileFilter) -> List[Any]:
    """
    SQL conditions of a filter.
    """

    conditions: List[Any] = [VaultFile.vault_id == vault_id, *state_conditions(criteria.state)]

    if criteria.folder_ids is not None:
        conditions.append(VaultFile.folder_id.in_(criteria.folder_ids or [-1]))

    if criteria.unfiled:
        conditions.append(VaultFile.folder_id.is_(None))

    if criteria.kinds:
        conditions.append(VaultFile.kind.in_(criteria.kinds))

    if criteria.pinned is not None:
        conditions.append(VaultFile.pinned.is_(criteria.pinned))

    if criteria.quarantined is not None:
        conditions.append(VaultFile.quarantined.is_(criteria.quarantined))

    if criteria.actor is not None:
        conditions.append(VaultFile.actor == criteria.actor)

    if criteria.tag_ids:
        conditions.append(exists(
            select(file_tags.c.file_id).where(file_tags.c.file_id == VaultFile.id, file_tags.c.tag_id.in_(criteria.tag_ids))
        ))

    for term in criteria.terms:
        conditions.append(VaultFile.name_key.contains(term, autoescape=True))

    return conditions


def ordering(criteria: FileFilter) -> List[Any]:
    """
    ORDER BY of a filter; ties broken by id.
    """

    column = {
        'name':    VaultFile.name_key,
        'updated': VaultFile.updated_at,
        'created': VaultFile.created_at,
        'size':    VaultFile.size,
        'kind':    VaultFile.kind,
    }[criteria.sort]

    if criteria.descending:
        return [column.desc(), VaultFile.id.desc()]

    return [column.asc(), VaultFile.id.asc()]
