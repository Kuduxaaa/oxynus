"""
A queue that takes turns between vaults (the scan runner's queue).

Scans wait in one line per vault, and the workers serve the lines in
turn: a vault that queued fifty scans gets one worker turn, then the
next vault with work gets one, and so on. Within a vault, scans run in
the order they were queued. It has the parts of `asyncio.Queue` the
runner uses (`put`, `get`, `get_nowait`, `empty`, `task_done`, `qsize`)
plus the waiting count
per vault for diagnostics and metrics.
"""

import asyncio

from collections import OrderedDict, deque
from typing import Deque, Dict, Hashable


class FairQueue:
    """
    Round-robin over keys, first in first out within a key.
    """

    def __init__(self) -> None:
        self._lines: "OrderedDict[Hashable, Deque[int]]" = OrderedDict()
        self._ready = asyncio.Condition()
        self._size = 0

    async def put(self, item: int, key: Hashable = None) -> None:
        """
        Queue an item in its key's line.
        """

        async with self._ready:
            self._lines.setdefault(key, deque()).append(item)
            self._size += 1
            self._ready.notify()

    async def get(self) -> int:
        """
        The next item: the head of the line whose turn it is.
        """

        async with self._ready:
            await self._ready.wait_for(lambda: self._size > 0)

            key, line = next(iter(self._lines.items()))
            item = line.popleft()
            self._size -= 1

            del self._lines[key]

            if line:
                self._lines[key] = line

            return item

    def get_nowait(self) -> int:
        """
        The next item at once.

        Raises:
            asyncio.QueueEmpty: Nothing waits.
        """

        if not self._size:
            raise asyncio.QueueEmpty

        key, line = next(iter(self._lines.items()))
        item = line.popleft()
        self._size -= 1

        del self._lines[key]

        if line:
            self._lines[key] = line

        return item

    def empty(self) -> bool:
        return self._size == 0

    def task_done(self) -> None:
        """
        Kept for the `asyncio.Queue` interface; nothing to track.
        """

    def qsize(self) -> int:
        return self._size

    def waiting(self) -> Dict[str, int]:
        """
        How many items wait per key.
        """

        return {str(key): len(line) for key, line in self._lines.items()}
