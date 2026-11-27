"""
Payload processing.

Each payload set has an ordered list of steps applied to every value it
yields, never to the template:

| op | arguments | effect |
|---|---|---|
| `prefix` | `value` | prepend |
| `suffix` | `value` | append |
| `replace` | `find`, `replace`, `regex` | replace every occurrence; a regex is bounded like intercept rules |
| `url_encode` | `all` | percent-encode reserved characters, or every byte with `all` |
| `url_decode` | | percent-decode (invalid UTF-8 becomes U+FFFD) |
| `base64_encode`, `base64_decode` | | standard alphabet, padded |
| `hex_encode`, `hex_decode` | | lower-case hex of the UTF-8 bytes |
| `case` | `mode`: `upper` or `lower` | change case |
| `hash` | `algorithm`: `md5`, `sha1`, `sha256`, `sha512` | hex digest of the UTF-8 bytes |

A decode step whose input is not valid, or whose bytes are not UTF-8
text, fails for that value: the request is not sent and its result
records the error.
"""

import base64
import hashlib

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional, Sequence, Tuple
from urllib.parse import quote, unquote

import regex

from app.core.intruder.limits import MAX_PAYLOAD_CHARS, MAX_STEP_CHARS, MAX_STEPS
from app.core.intruder.transforms import ProcessingError, base64_decode, hex_decode, url_encode_all
from app.core.proxy.intercept_rules import MAX_VALUE_LENGTH, PATTERN_WINDOW, REGEX_TIMEOUT


OPS = (
    'prefix', 'suffix', 'replace', 'url_encode', 'url_decode', 'base64_encode', 'base64_decode',
    'hex_encode', 'hex_decode', 'case', 'hash',
)

HASHES = ('md5', 'sha1', 'sha256', 'sha512')

CASES = ('upper', 'lower')


class StepError(ValueError):
    """
    Raised when a step is not acceptable.

    Attributes:
        index: Step index.
        field: Offending attribute.
        message: Human readable explanation.
    """

    def __init__(self, index: int, field: str, message: str):
        super().__init__(f'step {index + 1} {field}: {message}')

        self.index = index
        self.field = field
        self.message = message


@dataclass(frozen=True)
class Step:
    """
    One compiled step.

    Attributes:
        op: Operation name.
        apply: The transformation.
    """

    op:    str
    apply: Callable[[str], str]


def text_argument(spec: Mapping[str, Any], field: str, index: int, allow_empty: bool = True) -> str:
    """
    Read a text argument.

    Raises:
        StepError: Missing, not text, empty when not allowed, or too long.
    """

    value = spec.get(field, '')

    if not isinstance(value, str):
        raise StepError(index, field, 'must be text')

    if not value and not allow_empty:
        raise StepError(index, field, 'must not be empty')

    if len(value) > MAX_STEP_CHARS:
        raise StepError(index, field, f'at most {MAX_STEP_CHARS} characters')

    return value


def replacer(spec: Mapping[str, Any], index: int) -> Callable[[str], str]:
    """
    Compile a replace step.

    Raises:
        StepError: The find text is empty, too long or not a valid regex.
    """

    find = text_argument(spec, 'find', index, allow_empty=False)
    replacement = text_argument(spec, 'replace', index)

    if not spec.get('regex'):
        return lambda value: value.replace(find, replacement)

    if len(find) > MAX_VALUE_LENGTH:
        raise StepError(index, 'find', f'a regex may have at most {MAX_VALUE_LENGTH} characters')

    try:
        compiled = regex.compile(find)

    except regex.error as error:
        raise StepError(index, 'find', f'invalid regex: {error}') from error

    def apply(value: str) -> str:
        """
        Replace within the bounded window, in bounded time.
        """

        if len(value) > PATTERN_WINDOW:
            raise ProcessingError(f'replace: a regex sees at most {PATTERN_WINDOW} characters')

        try:
            return compiled.sub(lambda match: replacement, value, timeout=REGEX_TIMEOUT)

        except TimeoutError as error:
            raise ProcessingError(f'replace: the regex exceeded {REGEX_TIMEOUT * 1000:.0f} ms') from error

    return apply


def compile_step(spec: Mapping[str, Any], index: int) -> Step:
    """
    Compile one stored step.

    Args:
        spec: `{op, ...}`.
        index: Step index, for errors.

    Returns:
        The step.

    Raises:
        StepError: Unknown op or invalid argument.
    """

    op = spec.get('op')

    if op == 'prefix':
        prefix = text_argument(spec, 'value', index)

        return Step(op, lambda value: prefix + value)

    if op == 'suffix':
        suffix = text_argument(spec, 'value', index)

        return Step(op, lambda value: value + suffix)

    if op == 'replace':
        return Step(op, replacer(spec, index))

    if op == 'url_encode':
        return Step(op, url_encode_all if spec.get('all') else (lambda value: quote(value, safe='')))

    if op == 'url_decode':
        return Step(op, lambda value: unquote(value, errors='replace'))

    if op == 'base64_encode':
        return Step(op, lambda value: base64.b64encode(value.encode('utf-8')).decode('ascii'))

    if op == 'base64_decode':
        return Step(op, base64_decode)

    if op == 'hex_encode':
        return Step(op, lambda value: value.encode('utf-8').hex())

    if op == 'hex_decode':
        return Step(op, hex_decode)

    if op == 'case':
        mode = spec.get('mode')

        if mode not in CASES:
            raise StepError(index, 'mode', 'must be "upper" or "lower"')

        return Step(op, str.upper if mode == 'upper' else str.lower)

    if op == 'hash':
        algorithm = spec.get('algorithm')

        if algorithm not in HASHES:
            raise StepError(index, 'algorithm', f'must be one of {", ".join(HASHES)}')

        return Step(op, lambda value: hashlib.new(algorithm, value.encode('utf-8')).hexdigest())

    raise StepError(index, 'op', f'must be one of {", ".join(OPS)}')


def compile_steps(specs: Optional[Sequence[Mapping[str, Any]]]) -> Tuple[Step, ...]:
    """
    Compile a payload set's steps.

    Raises:
        StepError: Too many steps, or one is invalid.
    """

    specs = list(specs or [])

    if len(specs) > MAX_STEPS:
        raise StepError(MAX_STEPS, 'op', f'a payload set may have at most {MAX_STEPS} steps')

    return tuple(compile_step(spec, index) for index, spec in enumerate(specs))


def process(steps: Sequence[Step], value: str) -> str:
    """
    Apply steps to one value.

    Args:
        steps: Compiled steps.
        value: Payload value.

    Returns:
        The processed value.

    Raises:
        ProcessingError: A step failed or the result is too long.
    """

    for step in steps:
        value = step.apply(value)

        if len(value) > MAX_PAYLOAD_CHARS:
            raise ProcessingError(f'{step.op}: the payload grew past {MAX_PAYLOAD_CHARS} characters')

    return value
