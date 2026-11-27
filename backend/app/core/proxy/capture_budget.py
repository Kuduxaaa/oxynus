"""
Shared memory budget of captured body copies.

Each captured body is capped by the per-body limit, but many concurrent
large exchanges could still hold a lot of memory between the moment the
proxy copies their bodies and the moment the flow writer stores them. A
MemoryBudget bounds the total: every body buffer reserves the bytes it
keeps, and a buffer that cannot reserve more stops keeping data (its body
is truncated and flagged) while the traffic itself is relayed untouched.

Reservations are returned when the flow is stored or dropped, and as a
safety net when the buffer is garbage collected, so an exchange that ends
on an unexpected path never leaks budget. The proxy runs on one event
loop, so no locking is needed.
"""


class MemoryBudget:
    """
    Byte budget shared by every in-flight capture buffer.

    Attributes:
        limit: Maximum bytes kept at once.
        used: Bytes currently reserved.
        truncations: Buffers cut short by the budget since start.
    """

    def __init__(self, limit: int):
        self.limit = limit
        self.used = 0
        self.truncations = 0

    def reserve(self, wanted: int) -> int:
        """
        Reserve up to `wanted` bytes.

        Args:
            wanted: Bytes a buffer would like to keep.

        Returns:
            Bytes granted, between 0 and `wanted`.
        """

        granted = max(0, min(wanted, self.limit - self.used))
        self.used += granted

        return granted

    def release(self, amount: int) -> None:
        """
        Return reserved bytes.

        Args:
            amount: Bytes previously granted.
        """

        self.used = max(0, self.used - amount)


class Reservation:
    """
    The bytes one buffer holds from a budget.

    Attributes:
        budget: Budget the bytes come from.
        amount: Bytes currently held.
    """

    def __init__(self, budget: MemoryBudget):
        self.budget = budget
        self.amount = 0

    def take(self, wanted: int) -> int:
        """
        Reserve more bytes.

        Args:
            wanted: Bytes to add.

        Returns:
            Bytes granted.
        """

        granted = self.budget.reserve(wanted)
        self.amount += granted

        return granted

    def release(self) -> None:
        """
        Return every byte held; safe to call more than once.
        """

        if self.amount:
            self.budget.release(self.amount)
            self.amount = 0
