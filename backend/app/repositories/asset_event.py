"""
Asset history queries: recent entries of an asset and the bound that
drops the oldest ones.
"""

from typing import Iterable, List

from sqlalchemy import delete, func, select

from app.models import AssetEvent
from app.repositories.asset import chunks
from app.repositories.base import BaseRepository


class AssetEventRepository(BaseRepository[AssetEvent]):
    """
    Data access for asset history.
    """

    model = AssetEvent

    async def recent(self, asset_id: int, limit: int) -> List[AssetEvent]:
        """
        An asset's history, newest first.
        """

        return await self.all(
            select(AssetEvent).where(AssetEvent.asset_id == asset_id).order_by(AssetEvent.id.desc()).limit(limit)
        )

    async def prune(self, asset_ids: Iterable[int], keep: int) -> int:
        """
        Drop the oldest entries of assets that hold more than `keep`.

        Returns:
            Entries deleted.
        """

        deleted = 0

        for part in chunks(sorted(set(asset_ids))):
            result = await self.session.execute(
                select(AssetEvent.asset_id).where(AssetEvent.asset_id.in_(part)).group_by(AssetEvent.asset_id).having(func.count() > keep)
            )

            for asset_id in result.scalars().all():
                newest = select(AssetEvent.id).where(AssetEvent.asset_id == asset_id).order_by(AssetEvent.id.desc()).limit(keep)
                outcome = await self.session.execute(
                    delete(AssetEvent).where(AssetEvent.asset_id == asset_id, AssetEvent.id.not_in(newest))
                )
                deleted += int(outcome.rowcount or 0)

        return deleted
