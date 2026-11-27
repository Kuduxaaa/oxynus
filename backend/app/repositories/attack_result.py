"""
Attack result queries.

Results are paged with a keyset on `(sort column, idx)` of one attack,
backed by the `(attack_id, column, idx)` indexes, in either direction.
The caller checks that the attack belongs to the vault first.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sqlalchemy import ColumnElement, and_, func, insert, or_, select

from app.models import AttackResult
from app.repositories.base import BaseRepository


SORT_COLUMNS = {
    'index':  AttackResult.idx,
    'status': AttackResult.status_code,
    'length': AttackResult.response_size,
    'time':   AttackResult.duration_ms,
}


@dataclass
class ResultFilter:
    """
    Criteria for listing an attack's results.

    Attributes:
        sort: `index`, `status`, `length` or `time`.
        order: `asc` or `desc`.
        after: Cursor: (sort value, idx) of the last row seen.
        limit: Page size.
        statuses: Any of these status codes (0 = no response).
        matched: Only results that matched (True) or did not (False).
        error: Only results with (True) or without (False) an error.
        search: Case-insensitive substring of the payloads.
    """

    sort:     str = 'index'
    order:    str = 'asc'
    after:    Optional[Tuple[int, int]] = None
    limit:    int = 100
    statuses: Sequence[int] = ()
    matched:  Optional[bool] = None
    error:    Optional[bool] = None
    search:   Optional[str] = None


def like_pattern(text: str) -> str:
    """
    A LIKE pattern for a case-insensitive substring, wildcards escaped.
    """

    return '%' + text.lower().replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'


class AttackResultRepository(BaseRepository[AttackResult]):
    """
    Data access for attack results.
    """

    model = AttackResult

    def conditions(self, attack_id: int, criteria: ResultFilter) -> List[ColumnElement]:
        """
        Conditions of a filter, without the cursor.
        """

        found: List[ColumnElement] = [AttackResult.attack_id == attack_id]

        if criteria.statuses:
            found.append(AttackResult.status_code.in_(list(criteria.statuses)))

        if criteria.matched is not None:
            found.append(AttackResult.is_match == criteria.matched)

        if criteria.error is True:
            found.append(AttackResult.error.is_not(None))

        if criteria.error is False:
            found.append(AttackResult.error.is_(None))

        if criteria.search:
            found.append(func.lower(AttackResult.payload_text).like(like_pattern(criteria.search), escape='\\'))

        return found

    async def page(self, attack_id: int, criteria: ResultFilter) -> List[AttackResult]:
        """
        One page of results in the requested order.

        Args:
            attack_id: Attack primary key.
            criteria: Filters, sort and cursor.

        Returns:
            Results after the cursor.
        """

        column = SORT_COLUMNS[criteria.sort]
        descending = criteria.order == 'desc'
        query = select(AttackResult).where(*self.conditions(attack_id, criteria))

        if criteria.after is not None:
            value, idx = criteria.after

            if descending:
                query = query.where(or_(column < value, and_(column == value, AttackResult.idx < idx)))

            else:
                query = query.where(or_(column > value, and_(column == value, AttackResult.idx > idx)))

        if criteria.sort == 'index':
            order = [AttackResult.idx.desc() if descending else AttackResult.idx.asc()]

        else:
            order = [column.desc(), AttackResult.idx.desc()] if descending else [column.asc(), AttackResult.idx.asc()]

        return await self.all(query.order_by(*order).limit(criteria.limit))

    async def by_index(self, attack_id: int, idx: int) -> Optional[AttackResult]:
        """
        One result by its request index.
        """

        found = await self.all(select(AttackResult).where(AttackResult.attack_id == attack_id, AttackResult.idx == idx))

        return found[0] if found else None

    async def insert_many(self, rows: List[Dict[str, Any]]) -> None:
        """
        Insert finished results in one statement.
        """

        if rows:
            await self.session.execute(insert(AttackResult), rows)

    async def indices_from(self, attack_id: int, start: int, limit: int) -> List[int]:
        """
        Request indexes that already have a result, from an index on.
        """

        result = await self.session.execute(
            select(AttackResult.idx)
            .where(AttackResult.attack_id == attack_id, AttackResult.idx >= start)
            .order_by(AttackResult.idx)
            .limit(limit)
        )

        return [int(row[0]) for row in result.all()]

    @staticmethod
    def sort_value(result: AttackResult, sort: str) -> int:
        """
        A result's value of the sort column, for its cursor.
        """

        return int(getattr(result, SORT_COLUMNS[sort].key) or 0)
