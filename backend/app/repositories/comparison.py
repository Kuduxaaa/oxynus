"""
Comparison queries.

Saved comparisons of a vault are listed pinned first, then most recently
changed first. The flows a comparison references are read as summary
columns only, never their bodies.
"""

from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy import func, select

from app.models import Comparison, ProxyFlow
from app.repositories.base import BaseRepository


FLOW_COLUMNS = (
    ProxyFlow.id,
    ProxyFlow.method,
    ProxyFlow.scheme,
    ProxyFlow.host,
    ProxyFlow.port,
    ProxyFlow.path,
    ProxyFlow.status_code,
    ProxyFlow.request_size,
    ProxyFlow.response_size,
    ProxyFlow.created_at,
)


class ComparisonRepository(BaseRepository[Comparison]):
    """
    Data access for comparisons.
    """

    model = Comparison

    async def saved_of(self, vault_id: int, limit: int) -> List[Comparison]:
        """
        A vault's saved comparisons, pinned first, then newest change
        first.

        Args:
            vault_id: Owning vault.
            limit: Most comparisons returned.

        Returns:
            Saved comparisons.
        """

        changed = func.coalesce(Comparison.updated_at, Comparison.created_at)

        return await self.all(
            select(Comparison)
            .where(Comparison.vault_id == vault_id, Comparison.saved.is_(True))
            .order_by(Comparison.pinned.desc(), changed.desc(), Comparison.id.desc())
            .limit(limit)
        )

    async def working(self, vault_id: int) -> Optional[Comparison]:
        """
        The vault's working comparison, if it has one.
        """

        rows = await self.all(
            select(Comparison)
            .where(Comparison.vault_id == vault_id, Comparison.saved.is_(False))
            .order_by(Comparison.id)
            .limit(1)
        )

        return rows[0] if rows else None

    async def count_saved(self, vault_id: int) -> int:
        """
        Saved comparisons of a vault.
        """

        return await self.count(Comparison.vault_id == vault_id, Comparison.saved.is_(True))

    async def flows(self, vault_id: int, ids: Iterable[int]) -> Dict[int, Dict[str, Any]]:
        """
        Summary columns of the flows among `ids` that belong to a vault.

        Args:
            vault_id: Owning vault.
            ids: Flow ids.

        Returns:
            Columns by flow id; ids of other vaults or deleted flows are
            left out.
        """

        candidates = sorted({int(flow_id) for flow_id in ids if flow_id is not None})

        if not candidates:
            return {}

        result = await self.session.execute(
            select(*FLOW_COLUMNS).where(ProxyFlow.vault_id == vault_id, ProxyFlow.id.in_(candidates))
        )

        return {int(row.id): dict(row._mapping) for row in result.all()}
