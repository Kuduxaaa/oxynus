"""
A watchdog for tests that hang.

When one test runs longer than `LIMIT_SECONDS` (well under the CI
faulthandler timeout), every unfinished asyncio task in the process is
written to stderr with its stack, once per test. Thread dumps show only
that an event loop is waiting; this shows which task it waits for. CI
turns the block into an annotation.
"""

import asyncio
import gc
import sys
import threading
import time

from typing import Any, Dict, Optional


LIMIT_SECONDS = 240.0
MARK = '=== Pending asyncio tasks (test running too long) ==='

state: Dict[str, Any] = {'test': None, 'since': 0.0, 'dumped': False}


def dump(test: Optional[str]) -> None:
    """
    Write every pending task and its stack to the real stderr.
    """

    out = sys.__stderr__
    out.write(f'\n{MARK}\n{test}\n')

    for item in gc.get_objects():
        try:
            if not isinstance(item, asyncio.Task) or item.done():
                continue

            out.write(f'Task {item.get_name()}: {item.get_coro()!r}\n')

            for frame in item.get_stack(limit=12):
                out.write(f'  File "{frame.f_code.co_filename}", line {frame.f_lineno} in {frame.f_code.co_name}\n')

        except Exception as error:
            out.write(f'  (could not read a task: {type(error).__name__})\n')

    out.write('=== end of pending tasks ===\n')
    out.flush()


def watch() -> None:
    while True:
        time.sleep(5)

        if state['test'] and not state['dumped'] and time.monotonic() - state['since'] > LIMIT_SECONDS:
            state['dumped'] = True
            dump(state['test'])


def start() -> None:
    threading.Thread(target=watch, name='test-watchdog', daemon=True).start()


def begin(test: str) -> None:
    state.update(test=test, since=time.monotonic(), dumped=False)
