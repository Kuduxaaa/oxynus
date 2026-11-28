"""
Payload sources.

A payload set takes its values from one source:

- `collection`: a payload collection (`docs/guides/payloads.md`), read page by
  page by the runtime; its size comes from the collection;
- `list`: values given inline, bounded;
- `numbers`: an arithmetic range from `start` to `stop` inclusive with a
  non-zero `step`, each number written with a Python format
  specification (`d`, `04d`, `x`, `08b`, ...);
- `null`: `count` empty payloads, to repeat the base request.

Sources are stored as plain dicts (the attack's JSON); `build_source`
validates one and returns an object that knows its size and, for every
source but a collection, its values.
"""

from dataclasses import dataclass
from typing import Any, Mapping, Optional, Tuple, Union

from app.core.intruder.limits import MAX_FORMAT_CHARS, MAX_INLINE_CHARS, MAX_INLINE_ITEMS, MAX_PAYLOAD_CHARS, MAX_REQUESTS


KINDS = ('collection', 'list', 'numbers', 'null')

MAX_NUMBER = 10 ** 18


class SourceError(ValueError):
    """
    Raised when a source is not acceptable.

    Attributes:
        field: Offending attribute.
        message: Human readable explanation.
    """

    def __init__(self, field: str, message: str):
        super().__init__(f'{field}: {message}')

        self.field = field
        self.message = message


@dataclass(frozen=True)
class CollectionSource:
    """
    Values of a payload collection.

    Attributes:
        collection_id: Collection primary key.
    """

    collection_id: int

    kind = 'collection'


@dataclass(frozen=True)
class ListSource:
    """
    Values given inline.

    Attributes:
        values: The values in order.
    """

    values: Tuple[str, ...]

    kind = 'list'

    @property
    def count(self) -> int:
        """
        Number of values.
        """

        return len(self.values)

    def value(self, index: int) -> str:
        """
        Value at an index.
        """

        return self.values[index]


@dataclass(frozen=True)
class NumberSource:
    """
    An inclusive arithmetic range of formatted numbers.

    Attributes:
        start: First number.
        stop: Last number, reached when the step lands on it.
        step: Distance between numbers, not zero.
        format: Python format specification.
    """

    start:  int
    stop:   int
    step:   int
    format: str

    kind = 'numbers'

    @property
    def count(self) -> int:
        """
        Numbers in the range; 0 when the step points away from `stop`.
        """

        if (self.stop - self.start) * self.step < 0:
            return 0

        return (self.stop - self.start) // self.step + 1

    def value(self, index: int) -> str:
        """
        Formatted number at an index.
        """

        return format(self.start + index * self.step, self.format)


@dataclass(frozen=True)
class NullSource:
    """
    Empty payloads.

    Attributes:
        count: How many.
    """

    count: int

    kind = 'null'

    def value(self, index: int) -> str:
        """
        Always the empty string.
        """

        return ''


Source = Union[CollectionSource, ListSource, NumberSource, NullSource]


def integer(spec: Mapping[str, Any], field: str, default: Optional[int] = None) -> int:
    """
    Read an integer attribute.

    Raises:
        SourceError: It is missing or not an integer.
    """

    value = spec.get(field, default)

    if isinstance(value, bool) or not isinstance(value, int):
        raise SourceError(field, 'must be an integer')

    return value


def build_source(spec: Mapping[str, Any]) -> Source:
    """
    Validate a stored source.

    Args:
        spec: `{kind, ...}`.

    Returns:
        The source.

    Raises:
        SourceError: The source is malformed or over a limit.
    """

    kind = spec.get('kind')

    if kind == 'collection':
        return CollectionSource(integer(spec, 'collection_id'))

    if kind == 'list':
        values = spec.get('values')

        if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
            raise SourceError('values', 'must be a list of strings')

        if len(values) > MAX_INLINE_ITEMS:
            raise SourceError('values', f'at most {MAX_INLINE_ITEMS} values')

        if sum(len(value) for value in values) > MAX_INLINE_CHARS:
            raise SourceError('values', f'at most {MAX_INLINE_CHARS} characters together')

        if any(len(value) > MAX_PAYLOAD_CHARS for value in values):
            raise SourceError('values', f'a value may have at most {MAX_PAYLOAD_CHARS} characters')

        return ListSource(tuple(values))

    if kind == 'numbers':
        return numbers(spec)

    if kind == 'null':
        count = integer(spec, 'count')

        if not 1 <= count <= MAX_REQUESTS:
            raise SourceError('count', f'must be between 1 and {MAX_REQUESTS}')

        return NullSource(count)

    raise SourceError('kind', f'must be one of {", ".join(KINDS)}')


def numbers(spec: Mapping[str, Any]) -> NumberSource:
    """
    Validate a number range.

    Raises:
        SourceError: A bound or the format is not acceptable.
    """

    start = integer(spec, 'start')
    stop = integer(spec, 'stop')
    step = integer(spec, 'step', 1)
    spec_format = spec.get('format', 'd')

    if step == 0:
        raise SourceError('step', 'must not be zero')

    for field, value in (('start', start), ('stop', stop), ('step', step)):
        if abs(value) > MAX_NUMBER:
            raise SourceError(field, f'must be between -{MAX_NUMBER} and {MAX_NUMBER}')

    if not isinstance(spec_format, str) or len(spec_format) > MAX_FORMAT_CHARS or '{' in spec_format or '}' in spec_format:
        raise SourceError('format', f'must be a format specification of at most {MAX_FORMAT_CHARS} characters, e.g. "04d"')

    try:
        format(start, spec_format)

    except (ValueError, TypeError) as error:
        raise SourceError('format', f'is not a valid integer format: {error}') from error

    return NumberSource(start, stop, step, spec_format)
