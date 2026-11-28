"""
Server-sent events parsing shared by the adapters.

`parse_lines` turns the lines of an `text/event-stream` body into
`(event, data)` pairs: `data:` lines of one event are joined with
newlines, a blank line ends the event, comments (`:`) are skipped. The
OpenAI sentinel `[DONE]` is passed through as data for the adapter to
recognise.
"""

from typing import AsyncIterator, Iterable, List, Optional, Tuple


SseEvent = Tuple[Optional[str], str]


class SseParser:
    """
    Incremental parser: feed lines, collect finished events.
    """

    def __init__(self) -> None:
        self.event: Optional[str] = None
        self.data: List[str] = []

    def feed(self, line: str) -> Optional[SseEvent]:
        """
        Take one line (without its line break).

        Returns:
            A finished event, or None.
        """

        line = line.rstrip('\r')

        if not line:
            return self.flush()

        if line.startswith(':'):
            return None

        name, _, value = line.partition(':')
        value = value[1:] if value.startswith(' ') else value

        if name == 'event':
            self.event = value

        elif name == 'data':
            self.data.append(value)

        return None

    def flush(self) -> Optional[SseEvent]:
        """
        End the current event.

        Returns:
            The event, or None when nothing was collected.
        """

        if not self.data and self.event is None:
            return None

        event = (self.event, '\n'.join(self.data))
        self.event, self.data = None, []

        return event


async def parse_lines(lines: AsyncIterator[str]) -> AsyncIterator[SseEvent]:
    """
    Events of a stream of lines; an unterminated last event is emitted.
    """

    parser = SseParser()

    async for line in lines:
        event = parser.feed(line)

        if event is not None:
            yield event

    last = parser.flush()

    if last is not None:
        yield last


def parse_text(text: str) -> Iterable[SseEvent]:
    """
    Events of a whole body (tests, recorded fixtures).
    """

    parser = SseParser()
    found = []

    for line in text.split('\n'):
        event = parser.feed(line)

        if event is not None:
            found.append(event)

    last = parser.flush()

    if last is not None:
        found.append(last)

    return found
