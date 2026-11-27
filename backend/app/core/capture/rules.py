"""
Capture filter rules.

A capture rule tests one field of a finished exchange with one operator,
like an intercept rule (`app.core.proxy.intercept_rules`), whose
validation and bounds it mirrors:

- fields: `host`, `method`, `path` (without the query), `extension` (of
  the last path segment, without the dot) and `mime` (response media
  type without parameters; absent when there is no response);
- operators: equals, contains, starts_with, ends_with, wildcard (fnmatch,
  whole value, case-insensitive), regex (the `regex` package, searched
  anywhere) and one_of (a comma-separated list of exact values);
- host, method, extension and mime compare case-insensitively, path
  case-sensitively (except with wildcard);
- values are at most MAX_VALUE_LENGTH characters; a regex is compiled when
  the rule is built and rejected if it does not compile; regex and wildcard
  see at most PATTERN_WINDOW characters and each regex search stops after
  REGEX_TIMEOUT, counting as no match.

The module has no knowledge of storage, schemas or the API.
"""

import dataclasses
import fnmatch
import functools
import logging
import re

from typing import Callable, Dict, List, Literal, Optional

import regex

from app.core.capture.preset import path_extension
from app.core.proxy.intercept_rules import MAX_VALUE_LENGTH, PATTERN_WINDOW, REGEX_TIMEOUT, RuleError


logger = logging.getLogger('ph-proxy.capture')


CaptureAction = Literal['include', 'exclude']

CaptureField = Literal['host', 'method', 'path', 'extension', 'mime']

CaptureOperator = Literal['equals', 'contains', 'starts_with', 'ends_with', 'wildcard', 'regex', 'one_of']

ACTIONS   = frozenset({'include', 'exclude'})
FIELDS    = frozenset({'host', 'method', 'path', 'extension', 'mime'})
OPERATORS = frozenset({'equals', 'contains', 'starts_with', 'ends_with', 'wildcard', 'regex', 'one_of'})

CASELESS_FIELDS = frozenset({'host', 'method', 'extension', 'mime'})


@dataclasses.dataclass(frozen=True)
class CaptureSample:
    """
    The parts of a finished exchange capture rules look at.

    Attributes:
        method: Request method.
        host: Lower-cased host.
        path: Request path without the query.
        mime: Response media type without parameters, None without one.
    """

    method: str
    host:   str
    path:   str
    mime:   Optional[str] = None

    def values(self, field: CaptureField) -> List[str]:
        """
        Values of a field; a rule matches when any of them matches.

        Args:
            field: Rule field.

        Returns:
            Candidate values; empty for `mime` when there is no response
            media type.
        """

        if field == 'host':
            return [self.host]

        if field == 'method':
            return [self.method]

        if field == 'path':
            return [self.path or '/']

        if field == 'extension':
            return [path_extension(self.path)]

        return [self.mime.lower()] if self.mime else []


@dataclasses.dataclass(frozen=True)
class CaptureRule:
    """
    One capture filter rule, validated and compiled on construction.

    Attributes:
        id: Stable identifier.
        enabled: Disabled rules are kept but never apply.
        action: 'include' (record only matching exchanges) or 'exclude'
            (never record matching exchanges).
        field: Field the rule tests.
        operator: How `value` is compared.
        value: Text, pattern or comma-separated list.
        negate: Invert the outcome.
        note: Free text for the user.
    """

    id:       str
    enabled:  bool
    action:   CaptureAction
    field:    CaptureField
    operator: CaptureOperator
    value:    str
    negate:   bool = False
    note:     Optional[str] = None

    _test:   Callable[[str], bool] = dataclasses.field(default=None, init=False, repr=False, compare=False)
    _health: Dict[str, int] = dataclasses.field(default_factory=dict, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """
        Validate the rule and compile its comparison.

        Raises:
            RuleError: If an attribute is not acceptable.
        """

        if self.action not in ACTIONS:
            raise RuleError('action', f'must be one of {", ".join(sorted(ACTIONS))}')

        if self.field not in FIELDS:
            raise RuleError('field', f'must be one of {", ".join(sorted(FIELDS))}')

        if self.operator not in OPERATORS:
            raise RuleError('operator', f'must be one of {", ".join(sorted(OPERATORS))}')

        if not isinstance(self.value, str):
            raise RuleError('value', 'must be a string')

        if len(self.value) > MAX_VALUE_LENGTH:
            raise RuleError('value', f'must be at most {MAX_VALUE_LENGTH} characters')

        object.__setattr__(self, '_test', self._compile())

    def _compile(self) -> Callable[[str], bool]:
        """
        Build the comparison for one candidate value.

        Returns:
            Predicate over a value.

        Raises:
            RuleError: If a regular expression or a list is not acceptable.
        """

        caseless = self.field in CASELESS_FIELDS
        fold = str.lower if caseless else str

        if self.operator == 'regex':
            flags = regex.VERSION0 | (regex.IGNORECASE if caseless else 0)

            try:
                compiled = regex.compile(self.value, flags)

            except (regex.error, RecursionError, OverflowError, ValueError) as error:
                raise RuleError('value', f'invalid regular expression: {error}') from error

            return functools.partial(self._search, compiled)

        if self.operator == 'wildcard':
            compiled = re.compile(fnmatch.translate(self.value), re.IGNORECASE | re.DOTALL)

            return lambda subject: compiled.match(subject[:PATTERN_WINDOW]) is not None

        if self.operator == 'one_of':
            items = frozenset(self._items(fold))

            if not items:
                raise RuleError('value', 'one_of needs at least one comma-separated value')

            return lambda subject: fold(subject) in items

        expected = fold(self.value)

        if self.operator == 'equals':
            return lambda subject: fold(subject) == expected

        if self.operator == 'contains':
            return lambda subject: expected in fold(subject)

        if self.operator == 'starts_with':
            return lambda subject: fold(subject).startswith(expected)

        return lambda subject: fold(subject).endswith(expected)

    def _items(self, fold: Callable[[str], str]) -> List[str]:
        """
        Entries of a one_of list.

        Args:
            fold: Case folding of the field.

        Returns:
            Trimmed, non-empty entries; extensions lose a leading dot.
        """

        items = [fold(item.strip()) for item in self.value.split(',')]

        if self.field == 'extension':
            items = [item.lstrip('.') for item in items]

        return [item for item in items if item]

    def _search(self, compiled: regex.Pattern, subject: str) -> bool:
        """
        Search a value with the rule's regex, bounded in input and time.

        Args:
            compiled: Compiled pattern.
            subject: Candidate value.

        Returns:
            True on a match; False on no match or a timeout (logged on the
            rule's first timeout).
        """

        try:
            return compiled.search(subject[:PATTERN_WINDOW], timeout=REGEX_TIMEOUT) is not None

        except TimeoutError:
            self._health['timeouts'] = self.timeouts + 1

            if self.timeouts == 1:
                logger.warning(
                    'Capture rule %s: regex %r exceeded %.0f ms and counts as no match',
                    self.id,
                    self.value,
                    REGEX_TIMEOUT * 1000,
                )

            return False

    @property
    def timeouts(self) -> int:
        """
        Number of regex searches of this rule stopped by the timeout.

        Returns:
            Count since the rule was built.
        """

        return self._health.get('timeouts', 0)

    def matches(self, sample: CaptureSample) -> bool:
        """
        Test an exchange, ignoring `enabled`.

        Args:
            sample: Exchange parts.

        Returns:
            Whether any candidate value matches, inverted by `negate`.
        """

        found = any(self._test(value) for value in sample.values(self.field))

        return found != self.negate
