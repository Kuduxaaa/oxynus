"""
Proxy flow queries.
"""

from dataclasses import dataclass
from typing import List, Optional

from sqlalchemy import delete, func, or_, select

from app.models import ProxyFlow
from app.repositories.base import BaseRepository


@dataclass
class FlowFilter:
    """
    Criteria for listing HTTP history.

    Attributes:
        before_id: Return flows older than this id (cursor pagination).
        in_scope: Only in-scope (True) or out-of-scope (False) flows.
        host: Exact host.
        method: Exact HTTP method.
        status_class: Status family, e.g. 4 for 4xx.
        search: Case-insensitive substring of host or path.
        limit: Page size.
    """

    before_id:    Optional[int] = None
    in_scope:     Optional[bool] = None
    host:         Optional[str] = None
    method:       Optional[str] = None
    status_class: Optional[int] = None
    search:       Optional[str] = None
    limit:        int = 200


class ProxyFlowRepository(BaseRepository[ProxyFlow]):
    """
    Data access for captured HTTP flows.
    """

    model = ProxyFlow

    async def page_for_vault(self, vault_id: int, criteria: FlowFilter) -> List[ProxyFlow]:
        """
        Page through a vault's HTTP history, newest first.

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

        if criteria.in_scope is not None:
            query = query.where(ProxyFlow.in_scope.is_(criteria.in_scope))

        if criteria.host:
            query = query.where(ProxyFlow.host == criteria.host.lower())

        if criteria.method:
            query = query.where(ProxyFlow.method == criteria.method.upper())

        if criteria.status_class is not None:
            low = criteria.status_class * 100

            query = query.where(ProxyFlow.status_code >= low, ProxyFlow.status_code < low + 100)

        if criteria.search:
            pattern = f'%{criteria.search.lower()}%'

            query = query.where(or_(
                func.lower(ProxyFlow.host).like(pattern),
                func.lower(ProxyFlow.path).like(pattern),
            ))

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
