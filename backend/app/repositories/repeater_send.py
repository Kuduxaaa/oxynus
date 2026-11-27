"""
Repeater send queries: the revision history of a tab, newest first, in
keyset pages, and pruning past the per-tab bound.
"""

from typing import Dict, List, Optional, Sequence

from sqlalchemy import delete, func, select

from app.models import RepeaterSend
from app.repositories.base import BaseRepository


class RepeaterSendRepository(BaseRepository[RepeaterSend]):
    """
    Data access for Repeater sends.
    """

    model = RepeaterSend

    async def page(self, tab_id: int, before_id: Optional[int], limit: int) -> List[RepeaterSend]:
        """
        A page of a tab's sends, newest first.

        Args:
            tab_id: Owning tab.
            before_id: Only sends with a smaller id.
            limit: Page size.

        Returns:
            Sends.
        """

        query = select(RepeaterSend).where(RepeaterSend.tab_id == tab_id)

        if before_id is not None:
            query = query.where(RepeaterSend.id < before_id)

        return await self.all(query.order_by(RepeaterSend.id.desc()).limit(limit))

    async def latest(self, tab_ids: Sequence[int]) -> Dict[int, RepeaterSend]:
        """
        The newest send of each tab, for tabs that have one.
        """

        if not tab_ids:
            return {}

        newest = (
            select(func.max(RepeaterSend.id))
            .where(RepeaterSend.tab_id.in_(list(tab_ids)))
            .group_by(RepeaterSend.tab_id)
        )

        sends = await self.all(select(RepeaterSend).where(RepeaterSend.id.in_(newest)))

        return {send.tab_id: send for send in sends}

    async def counts(self, tab_ids: Sequence[int]) -> Dict[int, int]:
        """
        Number of sends kept per tab.
        """

        if not tab_ids:
            return {}

        result = await self.session.execute(
            select(RepeaterSend.tab_id, func.count())
            .where(RepeaterSend.tab_id.in_(list(tab_ids)))
            .group_by(RepeaterSend.tab_id)
        )

        return {int(tab_id): int(count) for tab_id, count in result.all()}

    async def prune(self, tab_id: int, keep: int) -> int:
        """
        Delete a tab's sends past the `keep` newest.

        Returns:
            Number of deleted sends.
        """

        result = await self.session.execute(
            select(RepeaterSend.id)
            .where(RepeaterSend.tab_id == tab_id)
            .order_by(RepeaterSend.id.desc())
            .offset(keep)
            .limit(1)
        )

        boundary = result.scalar_one_or_none()

        if boundary is None:
            return 0

        deleted = await self.session.execute(
            delete(RepeaterSend)
            .where(RepeaterSend.tab_id == tab_id, RepeaterSend.id <= boundary)
            .execution_options(synchronize_session=False)
        )

        return int(deleted.rowcount or 0)
