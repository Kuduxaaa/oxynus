"""
Intercept filter rules.

Pure matching logic that decides which messages the intercept holds, on top
of the switch, the direction options and the in-scope check. A rule tests
one field of a message with one operator; a RuleSet combines rules:

- an enabled rule applies to a direction when its `target` is that
  direction or 'both';
- a message is held only if it matches no applying exclude rule and, when
  at least one include rule applies to its direction, it matches at least
  one of them.

Fields:

- `method`, `host`, `path`, `url`, `query` describe the request line; for
  a response they are those of the request that produced it;
- `header` (with `header_name`) and `body` describe the held message
  itself: the request for a request, the response for a response;
- `status` and `mime` exist only on responses; rules on them must target
  'response'.

Case: host, method, header names and mime compare case-insensitively with
every operator. Every other field (path, url, query, header values, body,
status) compares case-sensitively, except with the wildcard operator,
which always ignores case.

Operators: equals, contains, starts_with and ends_with compare text;
wildcard is an fnmatch-style pattern (`*`, `?`, `[...]`) that must match
the whole value; regex is a regular expression (the `regex` package,
compatible with Python's `re` syntax, including atomic groups and
possessive quantifiers) searched anywhere in the value; anchor it with `^`
and `$` to match the whole value.

`negate` inverts the outcome of a rule: a negated header rule matches when
no header with that name has a matching value, including when the header
is absent.

Bounds: rules run on the proxy's event loop for every candidate message,
so a slow pattern would stall every connection, not only the held one.
Backtracking regexes can be exponential (`(a+)+$`) or polynomial
(`.*a.*b` is cubic: about 7 s on 4 KiB of input with Python's `re`), so
limiting the input alone cannot bound them. Three limits apply:

- values are at most MAX_VALUE_LENGTH (512) characters and regexes are
  compiled once, when the rule is built (on save and at startup); a
  pattern that does not compile is rejected;
- regex and wildcard patterns only see the first PATTERN_WINDOW (64 KiB)
  characters of a value, which keeps the cost of ordinary patterns small
  on large bodies. The trade-off is that a pattern cannot match text past
  that window, and a wildcard's trailing part (`*.json`) is tested
  against the cut value. Plain text operators are linear and see the
  whole value;
- each regex search is stopped after REGEX_TIMEOUT (50 ms). A search that
  times out counts as "no match" for that rule and message and is logged
  once per rule. This is the hard bound: the worst case per message is
  the number of regex rules times 50 ms. Wildcards are translated by
  `fnmatch` into patterns without nested backtracking and need no timeout.

Bodies are the held bytes only: at most the proxy body limit
(PROXY_BODY_LIMIT, 512 KiB by default), with content codings kept, so a
gzip-compressed body does not match text it contains.

The module has no knowledge of storage, schemas or the API.
"""

import dataclasses
import fnmatch
import functools
import logging
import re

from functools import cached_property
from typing import Callable, Dict, List, Literal, Optional, Tuple
from urllib.parse import urlsplit

import regex

from app.core.proxy.capture import Headers
from app.core.proxy.intercept import Direction, RequestMessage, ResponseMessage


logger = logging.getLogger('ph-proxy.intercept')


RuleAction = Literal['include', 'exclude']

RuleTarget = Literal['request', 'response', 'both']

RuleField = Literal['host', 'method', 'path', 'url', 'query', 'header', 'status', 'mime', 'body']

RuleOperator = Literal['equals', 'contains', 'starts_with', 'ends_with', 'wildcard', 'regex']

Verdict = Literal['no_include_rules', 'included', 'not_included', 'excluded']

ACTIONS   = frozenset({'include', 'exclude'})
TARGETS   = frozenset({'request', 'response', 'both'})
FIELDS    = frozenset({'host', 'method', 'path', 'url', 'query', 'header', 'status', 'mime', 'body'})
OPERATORS = frozenset({'equals', 'contains', 'starts_with', 'ends_with', 'wildcard', 'regex'})

RESPONSE_FIELDS = frozenset({'status', 'mime'})
CASELESS_FIELDS = frozenset({'host', 'method', 'mime'})

MAX_RULES        = 200
MAX_VALUE_LENGTH = 512
PATTERN_WINDOW   = 64 * 1024
REGEX_TIMEOUT    = 0.05


class RuleError(ValueError):
    """
    Raised when a rule is not acceptable.

    Attributes:
        field: Name of the offending rule attribute.
        message: Human readable explanation.
    """

    def __init__(self, field: str, message: str):
        super().__init__(f'{field}: {message}')

        self.field = field
        self.message = message


@dataclasses.dataclass(frozen=True)
class Sample:
    """
    The parts of a message rules look at.

    Attributes:
        direction: 'request' or 'response'.
        method: Request method.
        url: Absolute request URL.
        headers: Headers of the message itself (response headers for a
            response).
        body: Held body bytes of the message itself, at most the body
            limit; content codings are not removed.
        status_code: Response status, None for requests.
        mime: Media type override; when None it is read from the
            Content-Type header of a response.
    """

    direction:   Direction
    method:      str
    url:         str
    headers:     Headers = ()
    body:        bytes = b''
    status_code: Optional[int] = None
    mime:        Optional[str] = None

    @classmethod
    def of(cls, direction: Direction, request: RequestMessage, response: Optional[ResponseMessage] = None) -> 'Sample':
        """
        Build a sample from held messages.

        Args:
            direction: Which message is held.
            request: The request (for a response: the request as sent).
            response: The response, for response items.

        Returns:
            Sample.
        """

        if direction == 'response' and response is not None:
            return cls(
                direction   = direction,
                method      = request.method,
                url         = request.url,
                headers     = tuple(response.headers),
                body        = response.body,
                status_code = response.status_code,
            )

        return cls(
            direction = 'request',
            method    = request.method,
            url       = request.url,
            headers   = tuple(request.headers),
            body      = request.body,
        )

    @cached_property
    def _url_parts(self) -> Tuple[str, str, str]:
        """
        Host, path and query of the URL.

        Returns:
            Lower-cased host, path ('/' when empty) and query without '?'.
        """

        try:
            parts = urlsplit(self.url)
            host = parts.hostname or ''

        except ValueError:
            return '', '/', ''

        return host.lower(), parts.path or '/', parts.query

    @cached_property
    def body_text(self) -> str:
        """
        The held body decoded as UTF-8, invalid bytes replaced.

        Returns:
            Body text.
        """

        return self.body.decode('utf-8', errors='replace')

    @cached_property
    def media_type(self) -> str:
        """
        Media type of a response without parameters.

        Returns:
            Lower-cased type/subtype, empty for requests or when unknown.
        """

        if self.mime is not None:
            return self.mime.split(';', 1)[0].strip().lower()

        if self.direction != 'response':
            return ''

        value = next((value for name, value in self.headers if name.lower() == 'content-type'), '')

        return value.split(';', 1)[0].strip().lower()

    def values(self, field: RuleField, header_name: Optional[str] = None) -> List[str]:
        """
        Values of a field; a rule matches when any of them matches.

        Args:
            field: Rule field.
            header_name: Lower-cased header name, for 'header'.

        Returns:
            Candidate values; empty when the field does not exist on this
            message (a missing header, status or mime of a request).
        """

        host, path, query = self._url_parts

        if field == 'host':
            return [host]

        if field == 'method':
            return [self.method]

        if field == 'path':
            return [path]

        if field == 'query':
            return [query]

        if field == 'url':
            return [self.url]

        if field == 'header':
            return [value for name, value in self.headers if name.lower() == header_name]

        if field == 'status':
            return [] if self.status_code is None else [str(self.status_code)]

        if field == 'mime':
            return [self.media_type] if self.direction == 'response' else []

        return [self.body_text]


@dataclasses.dataclass(frozen=True)
class InterceptRule:
    """
    One intercept filter rule, validated and compiled on construction.

    Attributes:
        id: Stable identifier.
        enabled: Disabled rules are kept but never apply.
        action: 'include' or 'exclude'.
        target: 'request', 'response' or 'both'.
        field: Field the rule tests.
        operator: How `value` is compared.
        value: Text, wildcard or regular expression, at most
            MAX_VALUE_LENGTH characters.
        negate: Invert the outcome.
        header_name: Header tested, required for the 'header' field.
        note: Free text for the user.
    """

    id:          str
    enabled:     bool
    action:      RuleAction
    target:      RuleTarget
    field:       RuleField
    operator:    RuleOperator
    value:       str
    negate:      bool = False
    header_name: Optional[str] = None
    note:        Optional[str] = None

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

        if self.target not in TARGETS:
            raise RuleError('target', f'must be one of {", ".join(sorted(TARGETS))}')

        if self.field not in FIELDS:
            raise RuleError('field', f'must be one of {", ".join(sorted(FIELDS))}')

        if self.operator not in OPERATORS:
            raise RuleError('operator', f'must be one of {", ".join(sorted(OPERATORS))}')

        if not isinstance(self.value, str):
            raise RuleError('value', 'must be a string')

        if len(self.value) > MAX_VALUE_LENGTH:
            raise RuleError('value', f'must be at most {MAX_VALUE_LENGTH} characters')

        if self.field in RESPONSE_FIELDS and self.target != 'response':
            raise RuleError('target', f'{self.field} exists only on responses; target must be "response"')

        if self.field == 'header' and not self.header_name:
            raise RuleError('header_name', 'is required when field is "header"')

        if self.field != 'header' and self.header_name:
            raise RuleError('header_name', 'applies only when field is "header"')

        object.__setattr__(self, '_test', self._compile())

    def _compile(self) -> Callable[[str], bool]:
        """
        Build the comparison for one candidate value.

        Regex and wildcard predicates cut the value to PATTERN_WINDOW
        characters first, at the cost of not seeing text past the window;
        regex searches are also stopped after REGEX_TIMEOUT. Text
        operators see the whole value.

        Returns:
            Predicate over a value.

        Raises:
            RuleError: If a regular expression is not acceptable.
        """

        caseless = self.field in CASELESS_FIELDS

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

        expected = self.value.lower() if caseless else self.value
        fold = str.lower if caseless else str

        if self.operator == 'equals':
            return lambda subject: fold(subject) == expected

        if self.operator == 'contains':
            return lambda subject: expected in fold(subject)

        if self.operator == 'starts_with':
            return lambda subject: fold(subject).startswith(expected)

        return lambda subject: fold(subject).endswith(expected)

    def _search(self, compiled: regex.Pattern, subject: str) -> bool:
        """
        Search a value with the rule's regex, bounded in input and time.

        Args:
            compiled: Compiled pattern.
            subject: Candidate value.

        Returns:
            True on a match; False on no match or when the search exceeds
            REGEX_TIMEOUT (logged on the rule's first timeout).
        """

        try:
            return compiled.search(subject[:PATTERN_WINDOW], timeout=REGEX_TIMEOUT) is not None

        except TimeoutError:
            self._health['timeouts'] = self.timeouts + 1

            if self.timeouts == 1:
                logger.warning(
                    'Intercept rule %s: regex %r exceeded %.0f ms and counts as no match',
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

    def applies(self, direction: Direction) -> bool:
        """
        Whether the rule takes part in decisions for a direction.

        Args:
            direction: 'request' or 'response'.

        Returns:
            True when enabled and targeting that direction.
        """

        return self.enabled and self.target in (direction, 'both')

    def matches(self, sample: Sample) -> bool:
        """
        Test a message, ignoring `enabled` and `target`.

        Args:
            sample: Message parts.

        Returns:
            Whether any candidate value matches, inverted by `negate`.
        """

        header_name = self.header_name.lower() if self.header_name else None
        found = any(self._test(value) for value in sample.values(self.field, header_name))

        return found != self.negate


@dataclasses.dataclass(frozen=True)
class RuleOutcome:
    """
    How one rule saw a sample.

    Attributes:
        rule: The rule.
        applies: It is enabled and targets the sample's direction.
        matched: It matches the sample (negate applied); evaluated even
            when it does not apply.
    """

    rule:    InterceptRule
    applies: bool
    matched: bool


@dataclasses.dataclass(frozen=True)
class Evaluation:
    """
    Result of running a rule set against a sample.

    Attributes:
        held: The rules let the message be held.
        verdict: 'excluded' (an exclude rule matched), 'included' (an
            include rule matched), 'not_included' (include rules apply
            and none matched) or 'no_include_rules' (nothing excluded and
            no include rule applies).
        outcomes: One per rule, in order.
    """

    held:     bool
    verdict:  Verdict
    outcomes: Tuple[RuleOutcome, ...]


@dataclasses.dataclass(frozen=True)
class RuleSet:
    """
    An ordered, immutable list of rules.

    Order does not change the result; it is kept for display.

    Attributes:
        rules: The rules.
    """

    rules: Tuple[InterceptRule, ...] = ()

    def holds(self, sample: Sample) -> bool:
        """
        Whether the rules let a message be held.

        Stops at the first decisive rule.

        Args:
            sample: Message parts.

        Returns:
            True when no applying exclude rule matches and, if any include
            rule applies, at least one of them matches.
        """

        applying = [rule for rule in self.rules if rule.applies(sample.direction)]

        if any(rule.matches(sample) for rule in applying if rule.action == 'exclude'):
            return False

        includes = [rule for rule in applying if rule.action == 'include']

        return not includes or any(rule.matches(sample) for rule in includes)

    def evaluate(self, sample: Sample) -> Evaluation:
        """
        Run every rule and explain the result.

        Args:
            sample: Message parts.

        Returns:
            Evaluation consistent with `holds`.
        """

        outcomes = tuple(
            RuleOutcome(rule=rule, applies=rule.applies(sample.direction), matched=rule.matches(sample))
            for rule in self.rules
        )

        applying = [outcome for outcome in outcomes if outcome.applies]
        includes = [outcome for outcome in applying if outcome.rule.action == 'include']

        if any(outcome.matched for outcome in applying if outcome.rule.action == 'exclude'):
            return Evaluation(held=False, verdict='excluded', outcomes=outcomes)

        if not includes:
            return Evaluation(held=True, verdict='no_include_rules', outcomes=outcomes)

        if any(outcome.matched for outcome in includes):
            return Evaluation(held=True, verdict='included', outcomes=outcomes)

        return Evaluation(held=False, verdict='not_included', outcomes=outcomes)
