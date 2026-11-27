"""
Matcher kinds and the response sample they test (`app.core.intruder.matchers`).

Each `*_test` validates one stored matcher and returns its predicate.
Regex text matchers are bounded like intercept rules: compiled once,
searched in the first 64 KiB, stopped after 50 ms (counted, no match).
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, Mapping, Optional, Sequence, Tuple

import regex

from app.core.intruder.limits import MAX_STATUS_VALUES
from app.core.proxy.intercept_rules import MAX_VALUE_LENGTH, PATTERN_WINDOW, REGEX_TIMEOUT


PARTS = ('headers', 'body', 'any')

MODES = ('literal', 'regex')


class MatcherError(ValueError):
    """
    Raised when a matcher is not acceptable.

    Attributes:
        index: Matcher index.
        field: Offending attribute.
        message: Human readable explanation.
    """

    def __init__(self, index: int, field: str, message: str):
        super().__init__(f'matcher {index + 1} {field}: {message}')

        self.index = index
        self.field = field
        self.message = message


@dataclass(frozen=True)
class MatchSample:
    """
    What matchers look at.

    Attributes:
        status_code: Response status, None without a response.
        length: Response body length in bytes.
        duration_ms: Response time.
        headers: Response header pairs.
        body: Response body, content codings removed.
    """

    status_code: Optional[int]
    length:      int
    duration_ms: int
    headers:     Sequence[Tuple[str, str]] = ()
    body:        bytes = b''

    def part(self, name: str) -> str:
        """
        Text of a part: header lines, the body as UTF-8 (invalid bytes
        replaced), or both.
        """

        headers = ''.join(f'{key}: {value}\r\n' for key, value in self.headers)
        body = self.body.decode('utf-8', errors='replace')

        if name == 'headers':
            return headers

        if name == 'body':
            return body

        return headers + '\r\n' + body


def optional_int(spec: Mapping[str, Any], name: str, index: int) -> Optional[int]:
    """
    Read an optional non-negative integer.

    Raises:
        MatcherError: Not an integer or negative.
    """

    value = spec.get(name)

    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise MatcherError(index, name, 'must be a non-negative integer')

    return value


def status_test(spec: Mapping[str, Any], index: int) -> Callable[[MatchSample], bool]:
    """
    Compile a status matcher.
    """

    values = spec.get('values')

    if not isinstance(values, list) or not values or len(values) > MAX_STATUS_VALUES:
        raise MatcherError(index, 'values', f'must list 1 to {MAX_STATUS_VALUES} status codes')

    if not all(isinstance(value, int) and not isinstance(value, bool) and 100 <= value <= 599 for value in values):
        raise MatcherError(index, 'values', 'status codes are integers from 100 to 599')

    accepted = frozenset(values)

    return lambda sample: sample.status_code in accepted


def length_test(spec: Mapping[str, Any], index: int) -> Callable[[MatchSample], bool]:
    """
    Compile a length matcher.
    """

    low = optional_int(spec, 'min', index)
    high = optional_int(spec, 'max', index)

    if low is None and high is None:
        raise MatcherError(index, 'min', 'give min, max or both')

    if low is not None and high is not None and low > high:
        raise MatcherError(index, 'max', 'must not be below min')

    return lambda sample: (low is None or sample.length >= low) and (high is None or sample.length <= high)


def text_test(spec: Mapping[str, Any], index: int, timeouts: Dict[str, int]) -> Callable[[MatchSample], bool]:
    """
    Compile a text matcher.
    """

    part = spec.get('part', 'body')
    mode = spec.get('mode', 'literal')
    value = spec.get('value')
    sensitive = bool(spec.get('case_sensitive', False))

    if part not in PARTS:
        raise MatcherError(index, 'part', f'must be one of {", ".join(PARTS)}')

    if mode not in MODES:
        raise MatcherError(index, 'mode', 'must be "literal" or "regex"')

    if not isinstance(value, str) or not value or len(value) > MAX_VALUE_LENGTH:
        raise MatcherError(index, 'value', f'must be 1 to {MAX_VALUE_LENGTH} characters')

    if mode == 'literal':
        needle = value if sensitive else value.lower()

        return lambda sample: needle in (sample.part(part) if sensitive else sample.part(part).lower())

    try:
        compiled = regex.compile(value, 0 if sensitive else regex.IGNORECASE)

    except regex.error as error:
        raise MatcherError(index, 'value', f'invalid regex: {error}') from error

    def search(sample: MatchSample) -> bool:
        """
        Bounded regex search.
        """

        try:
            return compiled.search(sample.part(part)[:PATTERN_WINDOW], timeout=REGEX_TIMEOUT) is not None

        except TimeoutError:
            timeouts['regex'] = timeouts.get('regex', 0) + 1

            return False

    return search
