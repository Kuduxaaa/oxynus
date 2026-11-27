"""
Payload values of a running attack.

Inline lists, number ranges and null payloads are computed. A payload
collection is read from the database: one with at most
`COLLECTION_CACHE_ITEMS` items and `COLLECTION_CACHE_BYTES` bytes is read
once per run and kept, a larger one through a window of one page that
moves forward with the strategy (every strategy reads each set in order,
wrapping to the start for the inner set of a cluster bomb). A resumed
attack seeks its place once. Items lifted from captured traffic are
flagged `captured`, so agents and exports can mask them whole.

A collection that shrank during the attack yields an error for the
missing indexes instead of a value.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.intruder import AttackPlan, CollectionSource, ProcessingError, process
from app.core.intruder.limits import COLLECTION_CACHE_BYTES, COLLECTION_CACHE_ITEMS, COLLECTION_PAGE
from app.repositories import PayloadCollectionRepository, PayloadItemRepository


Value = Tuple[str, bool]


class PayloadMissing(LookupError):
    """
    Raised when a collection has no item at an index any more.
    """


class CollectionReader:
    """
    Values of one collection for one payload set.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession], collection_id: int):
        self._session_factory = session_factory
        self._collection_id = collection_id
        self._cache: Optional[List[Value]] = None
        self._loaded = False
        self._window: List[Tuple[int, int, str, bool]] = []
        self._start = 0

    async def _page(self, after: Optional[Tuple[int, int]], offset: int, limit: int) -> List[Tuple[int, int, str, bool]]:
        """
        Read one page in its own unit of work.
        """

        async with self._session_factory() as session:
            return await PayloadItemRepository(session).sourced_page(self._collection_id, after, offset, limit)

    async def _load(self) -> None:
        """
        Keep a small collection in memory.
        """

        self._loaded = True

        async with self._session_factory() as session:
            collection = await PayloadCollectionRepository(session).get(self._collection_id)

        if collection is None or (collection.item_count or 0) > COLLECTION_CACHE_ITEMS or (collection.total_bytes or 0) > COLLECTION_CACHE_BYTES:
            return

        values: List[Value] = []
        after: Optional[Tuple[int, int]] = None

        while True:
            rows = await self._page(after, 0, COLLECTION_PAGE)
            values.extend((row[2], row[3]) for row in rows)

            if len(rows) < COLLECTION_PAGE:
                break

            after = (rows[-1][0], rows[-1][1])

        self._cache = values

    async def value(self, index: int) -> Value:
        """
        The value at an index.

        Raises:
            PayloadMissing: The collection has no such item.
        """

        if not self._loaded:
            await self._load()

        if self._cache is not None:
            if index >= len(self._cache):
                raise PayloadMissing(index)

            return self._cache[index]

        if not self._start <= index < self._start + len(self._window):
            await self._seek(index)

        position = index - self._start

        if position >= len(self._window):
            raise PayloadMissing(index)

        row = self._window[position]

        return row[2], row[3]

    async def _seek(self, index: int) -> None:
        """
        Move the window to contain an index: the next page when it follows
        the window, else a page read from that offset.
        """

        following = self._window and index == self._start + len(self._window)

        if following:
            last = self._window[-1]
            self._window = await self._page((last[0], last[1]), 0, COLLECTION_PAGE)
            self._start = index

            return

        self._window = await self._page(None, index, COLLECTION_PAGE)
        self._start = index


@dataclass
class Resolved:
    """
    The payloads of one request.

    Attributes:
        values: Processed payload per position.
        records: `[{position, value, captured}]` as stored on the result.
        error: Why the payloads could not be produced.
    """

    values:  Dict[str, str] = field(default_factory=dict)
    records: List[Dict[str, Any]] = field(default_factory=list)
    error:   Optional[str] = None


class PayloadResolver:
    """
    Produces the processed payloads of each request.
    """

    def __init__(self, plan: AttackPlan, session_factory: async_sessionmaker[AsyncSession]):
        self._plan = plan
        self._readers: Dict[str, CollectionReader] = {
            key: CollectionReader(session_factory, payload_set.source.collection_id)
            for key, payload_set in plan.sets.items()
            if isinstance(payload_set.source, CollectionSource)
        }

    async def raw(self, key: str, index: int) -> Value:
        """
        The unprocessed value of a set at an index.
        """

        if key in self._readers:
            return await self._readers[key].value(index)

        return self._plan.sets[key].source.value(index), False

    async def resolve(self, assignments: Tuple[Tuple[str, str, int], ...]) -> Resolved:
        """
        Payloads of one request.

        Args:
            assignments: (position, set key, item index).

        Returns:
            Resolved, with `error` set when a value is missing or a
            processing step failed.
        """

        resolved = Resolved()

        for position, key, index in assignments:
            try:
                value, captured = await self.raw(key, index)
                value = process(self._plan.sets[key].steps, value)

            except PayloadMissing:
                resolved.error = f'Payload set {key} has no item {index}; its collection changed during the attack'

                return resolved

            except ProcessingError as error:
                resolved.records.append({'position': position, 'value': value, 'captured': captured})
                resolved.error = f'Processing failed for position {position}: {error}'

                return resolved

            resolved.values[position] = value
            resolved.records.append({'position': position, 'value': value, 'captured': captured})

        return resolved
