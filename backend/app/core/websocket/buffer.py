"""
Bounded copy of one message payload.

Like a captured body (`app.core.proxy.capture.BodyBuffer`), a payload keeps
at most its limit, and every kept byte is reserved from the shared capture
memory budget. A session cap (bytes left for the whole session) can cut a
payload shorter than its own limit; `feed` is told how much room the
session has left.
"""

import weakref

from typing import List, Optional

from app.core.proxy.capture_budget import MemoryBudget, Reservation


class PayloadBuffer:
    """
    Accumulates a payload up to a byte limit.

    Attributes:
        limit: Maximum bytes kept.
        kept: Bytes kept so far.
        truncated: Data was discarded (limit, session room or budget).
        budget_truncated: The shared memory budget cut the payload.
    """

    def __init__(self, limit: int, budget: Optional[MemoryBudget] = None):
        self.limit = limit
        self.kept = 0
        self.truncated = False
        self.budget_truncated = False
        self._chunks: List[bytes] = []
        self._reservation: Optional[Reservation] = None

        if budget is not None:
            self._reservation = Reservation(budget)
            weakref.finalize(self, self._reservation.release)

    @property
    def full(self) -> bool:
        """
        Whether no further byte will be kept.
        """

        return self.kept >= self.limit

    def feed(self, data: bytes, room: int) -> int:
        """
        Keep the start of a chunk.

        Args:
            data: Payload bytes (unmasked, inflated).
            room: Bytes the session may still store.

        Returns:
            Bytes kept from this chunk.
        """

        if not data:
            return 0

        wanted = min(len(data), self.limit - self.kept, max(room, 0))

        if wanted < len(data):
            self.truncated = True

        if wanted <= 0:
            return 0

        granted = wanted

        if self._reservation is not None:
            granted = self._reservation.take(wanted)

        if granted < wanted:
            self._cut_by_budget()

        if granted:
            self._chunks.append(data[:granted])
            self.kept += granted

        return granted

    def _cut_by_budget(self) -> None:
        """
        Stop keeping data for good because the shared budget is exhausted.
        """

        self.truncated = True
        self.limit = self.kept

        if not self.budget_truncated:
            self.budget_truncated = True
            self._reservation.budget.truncations += 1

    def value(self) -> bytes:
        """
        Kept payload bytes.

        Returns:
            Concatenated payload.
        """

        return b''.join(self._chunks)

    def release(self) -> None:
        """
        Return the reserved bytes to the budget; safe to call twice.
        """

        if self._reservation is not None:
            self._reservation.release()
