"""
Grep matchers evaluated on every attack response.

| kind | attributes | matches when |
|---|---|---|
| `status` | `values` | the status code is one of the values |
| `length` | `min`, `max` | the response body length is within the bounds (either may be omitted) |
| `text` | `part` (`headers`, `body`, `any`), `mode` (`literal`, `regex`), `value`, `case_sensitive` | the text occurs in that part |
| `time` | `above_ms` | the response took longer |

Every matcher takes `negate`, and has an `id` (given, or `m1`, `m2`, ...
in order). A result records the ids of the matchers that matched.

Bounds are those of intercept rules (`app.core.proxy.intercept_rules`):
a value has at most 512 characters, a regex is compiled when the attack
is saved, sees only the first 64 KiB of a part and each search stops
after 50 ms, counting as no match. Literal matching is linear and sees
the whole part. The body is the stored copy with content codings
removed (bounded), so a gzip response matches the text it contains.
"""

import re

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from app.core.intruder.limits import MAX_MATCHERS
from app.core.intruder.matcher_kinds import MatcherError, MatchSample, length_test, optional_int, status_test, text_test


KINDS = ('status', 'length', 'text', 'time')

ID_PATTERN = re.compile(r'^[A-Za-z0-9_.-]{1,32}$')


@dataclass(frozen=True)
class Matcher:
    """
    One compiled matcher.

    Attributes:
        id: Identifier recorded on matching results.
        kind: Matcher kind.
        test: Predicate on a sample, before negation.
        negate: Invert the outcome.
        timeouts: Regex searches stopped by the time bound.
    """

    id:       str
    kind:     str
    test:     Callable[[MatchSample], bool]
    negate:   bool = False
    timeouts: Dict[str, int] = field(default_factory=dict, compare=False)

    def matches(self, sample: MatchSample) -> bool:
        """
        Evaluate the matcher.
        """

        return self.test(sample) != self.negate


def compile_matcher(spec: Mapping[str, Any], index: int) -> Matcher:
    """
    Compile one stored matcher.

    Raises:
        MatcherError: Unknown kind or invalid attribute.
    """

    kind = spec.get('kind')
    matcher_id = spec.get('id') or f'm{index + 1}'
    timeouts: Dict[str, int] = {}

    if not isinstance(matcher_id, str) or not ID_PATTERN.match(matcher_id):
        raise MatcherError(index, 'id', 'must be 1 to 32 letters, digits, ".", "_" or "-"')

    if kind == 'status':
        test = status_test(spec, index)

    elif kind == 'length':
        test = length_test(spec, index)

    elif kind == 'text':
        test = text_test(spec, index, timeouts)

    elif kind == 'time':
        above = optional_int(spec, 'above_ms', index)

        if above is None:
            raise MatcherError(index, 'above_ms', 'is required')

        test = lambda sample: sample.duration_ms > above

    else:
        raise MatcherError(index, 'kind', f'must be one of {", ".join(KINDS)}')

    return Matcher(matcher_id, kind, test, bool(spec.get('negate', False)), timeouts)


def compile_matchers(specs: Optional[Sequence[Mapping[str, Any]]]) -> Tuple[Matcher, ...]:
    """
    Compile an attack's matchers.

    Raises:
        MatcherError: Too many, a duplicate id, or an invalid matcher.
    """

    specs = list(specs or [])

    if len(specs) > MAX_MATCHERS:
        raise MatcherError(MAX_MATCHERS, 'kind', f'an attack may have at most {MAX_MATCHERS} matchers')

    matchers = tuple(compile_matcher(spec, index) for index, spec in enumerate(specs))
    seen: List[str] = []

    for index, matcher in enumerate(matchers):
        if matcher.id in seen:
            raise MatcherError(index, 'id', f'"{matcher.id}" is used twice')

        seen.append(matcher.id)

    return matchers


def evaluate(matchers: Sequence[Matcher], sample: MatchSample) -> List[str]:
    """
    Ids of the matchers a response matches.

    Args:
        matchers: Compiled matchers.
        sample: The response.

    Returns:
        Matching ids in matcher order.
    """

    return [matcher.id for matcher in matchers if matcher.matches(sample)]
