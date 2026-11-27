"""
Proxy flow queries.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from sqlalchemy import delete, func, select

from app.models import ProxyFlow
from app.repositories.base import BaseRepository
from app.repositories.flow_match import FlowMatch, match_conditions


@dataclass
class FlowFilter(FlowMatch):
    """
    Criteria for listing HTTP history: the request's own filters
    (inherited from `FlowMatch`), a saved view, and the cursor.

    Attributes:
        before_id: Return flows older than this id (cursor pagination).
        view_id: Saved view whose query must also hold.
        limit: Page size.
        views: Resolved saved-view criteria; each must hold as well. Filled
            by the service from `view_id`.
    """

    before_id: Optional[int] = None
    view_id:   Optional[int] = None
    limit:     int = 200
    views:     List[FlowMatch] = field(default_factory=list)


class ProxyFlowRepository(BaseRepository[ProxyFlow]):
    """
    Data access for captured HTTP flows.
    """

    model = ProxyFlow

    async def page_for_vault(self, vault_id: int, criteria: FlowFilter) -> List[ProxyFlow]:
        """
        Page through a vault's HTTP history, newest first.

        Every filter, including tags, bookmarks and saved views, is a
        condition of the same keyset query, so pages stay exact whatever
        the filters select.

        Args:
            vault_id: Owning vault.
            criteria: Filter and pagination criteria.

        Returns:
            One page of flows.
        """

        query = (
            select(ProxyFlow)
            .where(ProxyFlow.vault_id == vault_id)
            .order_by(ProxyFlow.id.desc())
            .limit(criteria.limit)
        )

        if criteria.before_id is not None:
            query = query.where(ProxyFlow.id < criteria.before_id)

        for match in (criteria, *criteria.views):
            query = query.where(*match_conditions(match))

        return await self.all(query)

    async def hosts_for_vault(self, vault_id: int) -> List[tuple]:
        """
        List distinct hosts seen in a vault's history with request counts.

        Args:
            vault_id: Owning vault.

        Returns:
            Tuples of (host, in_scope, count) ordered by count descending.
        """

        query = (
            select(ProxyFlow.host, ProxyFlow.in_scope, func.count(ProxyFlow.id))
            .where(ProxyFlow.vault_id == vault_id)
            .group_by(ProxyFlow.host, ProxyFlow.in_scope)
            .order_by(func.count(ProxyFlow.id).desc())
        )

        result = await self.session.execute(query)

        return [tuple(row) for row in result.all()]

    async def clear_vault(self, vault_id: int) -> int:
        """
        Delete a vault's entire HTTP history.

        Args:
            vault_id: Owning vault.

        Returns:
            Number of deleted flows.
        """

        result = await self.session.execute(
            delete(ProxyFlow).where(ProxyFlow.vault_id == vault_id)
        )

        return int(result.rowcount or 0)
