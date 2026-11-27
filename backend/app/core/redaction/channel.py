"""
Which interface the current unit of work serves.

The MCP toolkit marks every tool call as an agent call. Code that must
never run on an agent's behalf, such as changing a redaction policy,
checks `in_agent_call` and refuses, so an agent cannot widen its own
access through any in-process path.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator


_AGENT_CALL: ContextVar[bool] = ContextVar('phantom_agent_call', default=False)


@contextmanager
def agent_call() -> Iterator[None]:
    """
    Mark the enclosed code as running for an agent.

    Yields:
        Nothing; the mark is removed on exit.
    """

    token = _AGENT_CALL.set(True)

    try:
        yield

    finally:
        _AGENT_CALL.reset(token)


def in_agent_call() -> bool:
    """
    Whether the current code runs for an agent.

    Returns:
        True inside an MCP tool or resource call.
    """

    return _AGENT_CALL.get()
