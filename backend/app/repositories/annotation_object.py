"""
Lookups of the research objects annotations point at.

An annotation's `object_id` is a polymorphic reference, so the database
cannot check it. These queries answer, per kind, which ids are objects
of a vault; the annotation services refuse any other id.
"""

from typing import Iterable, Set

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AnnotationKind, Finding, ProxyFlow, ResearchAsset, Target


def owned(kind: AnnotationKind, vault_id: int) -> Select:
    """
    The ids of every object of one kind in a vault, as a subquery.

    Args:
        kind: Object kind.
        vault_id: Owning vault.

    Returns:
        A select of object ids.
    """

    if kind == AnnotationKind.FLOW:
        return select(ProxyFlow.id).where(ProxyFlow.vault_id == vault_id)

    if kind == AnnotationKind.TARGET:
        return select(Target.id).where(Target.vault_id == vault_id)

    if kind == AnnotationKind.ASSET:
        return select(ResearchAsset.id).where(ResearchAsset.vault_id == vault_id)

    return select(Finding.id).join(Target, Finding.target_id == Target.id).where(Target.vault_id == vault_id)


class AnnotationObjectRepository:
    """
    Existence checks across the annotatable models.

    Attributes:
        session: Database session of the current unit of work.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def existing(self, vault_id: int, kind: AnnotationKind, ids: Iterable[int]) -> Set[int]:
        """
        The ids among the given ones that are objects of a vault.

        Args:
            vault_id: Owning vault.
            kind: Object kind.
            ids: Candidate ids.

        Returns:
            The ids that exist in the vault.
        """

        candidates = sorted(set(ids))

        if not candidates:
            return set()

        query = owned(kind, vault_id)
        column = query.selected_columns[0]
        result = await self.session.execute(query.where(column.in_(candidates)))

        return set(result.scalars().all())


def findings_of_target(target_id: int) -> Select:
    """
    The findings of one target, which deleting the target removes too.

    Args:
        target_id: Target primary key.

    Returns:
        A select of finding ids.
    """

    return select(Finding.id).where(Finding.target_id == target_id)
