"""
Proxy flow queries.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from sqlalchemy import ColumnElement, delete, func, insert, select, update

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
        after_id: Return flows newer than this id (cursor of an
            oldest-first walk).
        oldest_first: Order by ascending id instead of newest first.
        view_id: Saved view whose query must also hold.
        limit: Page size.
        ids: Only these flows (an explicit selection, e.g. for export).
        views: Resolved saved-view criteria; each must hold as well. Filled
            by the service from `view_id`.
    """

    before_id:    Optional[int] = None
    after_id:     Optional[int] = None
    oldest_first: bool = False
    view_id:      Optional[int] = None
    limit:        int = 200
    ids:          Sequence[int] = ()
    views:        List[FlowMatch] = field(default_factory=list)


def filter_conditions(vault_id: int, criteria: FlowFilter) -> List[ColumnElement]:
    """
    Every condition of a history filter except the cursor.

    Args:
        vault_id: Owning vault.
        criteria: Filter criteria.

    Returns:
        Conditions on `ProxyFlow`, combined with AND by the caller.
    """

    conditions: List[ColumnElement] = [ProxyFlow.vault_id == vault_id]

    if criteria.ids:
        conditions.append(ProxyFlow.id.in_(sorted(set(criteria.ids))))

    for match in (criteria, *criteria.views):
        conditions.extend(match_conditions(match))

    return conditions


class ProxyFlowRepository(BaseRepository[ProxyFlow]):
    """
    Data access for captured HTTP flows.
    """

    model = ProxyFlow

    async def page_for_vault(self, vault_id: int, criteria: FlowFilter) -> List[ProxyFlow]:
        """
        Page through a vault's HTTP history, newest first (or oldest
        first with `oldest_first`).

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
            .where(*filter_conditions(vault_id, criteria))
            .order_by(ProxyFlow.id.asc() if criteria.oldest_first else ProxyFlow.id.desc())
            .limit(criteria.limit)
        )

        if criteria.before_id is not None:
            query = query.where(ProxyFlow.id < criteria.before_id)

        if criteria.after_id is not None:
            query = query.where(ProxyFlow.id > criteria.after_id)

        return await self.all(query)

    async def count_matching(self, vault_id: int, criteria: FlowFilter) -> int:
        """
        Count the flows a history filter selects, ignoring the cursor and
        the page size.

        Args:
            vault_id: Owning vault.
            criteria: Filter criteria.

        Returns:
            Number of matching flows.
        """

        return await self.count(*filter_conditions(vault_id, criteria))

    async def insert_many(self, rows: List[Dict[str, Any]]) -> None:
        """
        Insert many flows in one statement, without loading them back.

        Args:
            rows: Column values per flow; every row has the same keys.
        """

        if rows:
            await self.session.execute(insert(ProxyFlow), rows)

    async def insert_one(self, values: Dict[str, Any]) -> int:
        """
        Insert one flow without loading it back.

        Args:
            values: Column values.

        Returns:
            The new flow id.
        """

        return int(await self.session.scalar(insert(ProxyFlow).values(**values).returning(ProxyFlow.id)))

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

    async def distinct_hosts(self, vault_id: int) -> List[str]:
        """
        Every host seen in a vault's history.

        Args:
            vault_id: Owning vault.

        Returns:
            Distinct hosts.
        """

        result = await self.session.execute(
            select(ProxyFlow.host).where(ProxyFlow.vault_id == vault_id).distinct()
        )

        return [row[0] for row in result.all()]

    async def set_in_scope(self, vault_id: int, hosts: List[str], in_scope: bool) -> int:
        """
        Set the in-scope flag of every flow to the given hosts.

        Only rows whose flag differs are written. Hosts are sent in chunks
        to stay below the database parameter limit.

        Args:
            vault_id: Owning vault.
            hosts: Hosts to update.
            in_scope: New flag.

        Returns:
            Number of flows changed.
        """

        changed = 0

        for start in range(0, len(hosts), 500):
            result = await self.session.execute(
                update(ProxyFlow)
                .where(
                    ProxyFlow.vault_id == vault_id,
                    ProxyFlow.host.in_(hosts[start:start + 500]),
                    ProxyFlow.in_scope.is_not(in_scope),
                )
                .values(in_scope=in_scope)
                .execution_options(synchronize_session=False)
            )
            changed += int(result.rowcount or 0)

        return changed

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
