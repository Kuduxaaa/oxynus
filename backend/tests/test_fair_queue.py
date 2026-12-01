"""
The scan runner's queue takes turns between vaults: a vault with many
queued scans cannot hold every worker while another vault waits.
"""

import asyncio

from app.runtime.fair_queue import FairQueue


def test_vaults_take_turns_and_keep_their_order() -> None:
    async def run() -> list:
        queue = FairQueue()

        for scan_id in (1, 2, 3, 4, 5):
            await queue.put(scan_id, 'busy')

        await queue.put(10, 'quiet')
        await queue.put(11, 'other')

        assert queue.qsize() == 7 and queue.waiting() == {'busy': 5, 'quiet': 1, 'other': 1}

        return [await queue.get() for _ in range(7)]

    assert asyncio.run(run()) == [1, 10, 11, 2, 3, 4, 5]


def test_a_worker_waits_for_work() -> None:
    async def run() -> int:
        queue = FairQueue()
        waiter = asyncio.create_task(queue.get())

        await asyncio.sleep(0.01)
        assert not waiter.done()

        await queue.put(7, 'a')

        return await asyncio.wait_for(waiter, 1)

    assert asyncio.run(run()) == 7
