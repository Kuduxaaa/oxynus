"""
Repeater sends in flight (`docs/guides/repeater.md`).

A tab sends one request at a time. The service that sends it runs the
network exchange as a task registered here, so a cancel request served
by another unit of work can stop it. Nothing is persisted: a send is
written once it has ended, and a restart ends every send in flight
without a record.
"""

import asyncio

from typing import Any, Dict, Optional

from app.core.exceptions import InvalidStateError


class RepeaterRuntime:
    """
    The sends in flight, by tab.

    Attributes:
        api_prefix: REST API prefix, for the agent guard on destinations.
        settings: Application settings, for the configuration key that
            decrypts session profiles.
    """

    def __init__(self, api_prefix: str):
        self.api_prefix = api_prefix
        self._running: Dict[int, asyncio.Task] = {}
        self.safety: Optional[Any] = None
        self.engagement: Optional[Any] = None
        self.settings: Optional[Any] = None

    def sending(self, tab_id: int) -> bool:
        """
        Whether a tab has a send in flight.
        """

        task = self._running.get(tab_id)

        return task is not None and not task.done()

    def claim(self, tab_id: int, task: asyncio.Task) -> None:
        """
        Register a tab's send.

        Args:
            tab_id: Sending tab.
            task: The network exchange.

        Raises:
            InvalidStateError: The tab already has a send in flight.
        """

        if self.sending(tab_id):
            raise InvalidStateError('This tab is already sending; wait for the response or cancel it', details={'tab_id': tab_id})

        self._running[tab_id] = task

    def release(self, tab_id: int, task: asyncio.Task) -> None:
        """
        Forget a tab's send once it has ended.
        """

        if self._running.get(tab_id) is task:
            del self._running[tab_id]

    def cancel(self, tab_id: int) -> bool:
        """
        Cancel a tab's send in flight.

        Returns:
            True when a send was cancelled.
        """

        task = self._running.get(tab_id)

        if task is None or task.done():
            return False

        task.cancel()

        return True

    def cancel_all(self) -> int:
        """
        Cancel every send in flight (the emergency stop).

        Returns:
            How many sends were cancelled.
        """

        return sum(1 for tab_id in list(self._running) if self.cancel(tab_id))

    async def close(self) -> None:
        """
        Cancel every send in flight and wait for them to end.
        """

        tasks = [task for task in self._running.values() if not task.done()]

        for task in tasks:
            task.cancel()

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        self._running.clear()
