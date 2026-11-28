"""
Semantic versions and version ranges of skills.

A version is `MAJOR.MINOR.PATCH` with an optional `-prerelease`; a
prerelease sorts before its release. A range is one or more comparators
separated by commas or spaces, all of which must hold:

    >=1.0   <2.0.0   =1.2.3   1.2.3   ^1.2   ~1.2   1.x   *

`^1.2` allows changes that keep the major number (`>=1.2.0 <2.0.0`),
`~1.2` changes that keep the minor number (`>=1.2.0 <1.3.0`), and a
missing minor or patch number counts as 0.
"""

import re

from dataclasses import dataclass
from typing import List, Optional, Tuple


VERSION = re.compile(r'^(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})(?:-([0-9A-Za-z.-]{1,32}))?$')

PARTIAL = re.compile(r'^(0|[1-9]\d{0,5}|[xX*])(?:\.(0|[1-9]\d{0,5}|[xX*]))?(?:\.(0|[1-9]\d{0,5}|[xX*]))?$')

COMPARATOR = re.compile(r'^(>=|<=|>|<|=|\^|~)?\s*(.+)$')

MAX_RANGE_CHARS = 64


@dataclass(frozen=True, order=True)
class Version:
    """
    A parsed semantic version, ordered by precedence.

    Attributes:
        major: Major number.
        minor: Minor number.
        patch: Patch number.
        release: 1 for a release, 0 for a prerelease (sorts first).
        prerelease: Prerelease label, empty for a release.
    """

    major:      int
    minor:      int
    patch:      int
    release:    int = 1
    prerelease: str = ''

    @classmethod
    def parse(cls, text: str) -> 'Version':
        """
        Parse `MAJOR.MINOR.PATCH[-prerelease]`.

        Raises:
            ValueError: The text is not a semantic version.
        """

        match = VERSION.match((text or '').strip())

        if not match:
            raise ValueError(f'{text!r} is not a semantic version (MAJOR.MINOR.PATCH)')

        major, minor, patch, pre = match.groups()

        return cls(int(major), int(minor), int(patch), 0 if pre else 1, pre or '')

    def bump_patch(self) -> 'Version':
        """
        The next patch release.
        """

        return Version(self.major, self.minor, self.patch + 1)

    def __str__(self) -> str:
        """
        The canonical text form.
        """

        core = f'{self.major}.{self.minor}.{self.patch}'

        return f'{core}-{self.prerelease}' if self.prerelease else core


def valid_version(text: str) -> bool:
    """
    Whether a text is a semantic version.
    """

    return bool(VERSION.match((text or '').strip()))


def partial(text: str) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    """
    The numbers of a partial version; None for a missing or wildcard part.

    Raises:
        ValueError: The text is not a partial version.
    """

    match = PARTIAL.match(text)

    if not match:
        raise ValueError(f'{text!r} is not a version')

    return tuple(None if part is None or part in 'xX*' else int(part) for part in match.groups())


def bounds(operator: str, text: str) -> List[Tuple[str, Version]]:
    """
    One comparator as simple bounds (`>=`, `<`, ...).

    Raises:
        ValueError: The comparator is not valid.
    """

    if valid_version(text):
        exact = Version.parse(text)
        numbers = (exact.major, exact.minor, exact.patch)

    else:
        exact = None
        numbers = partial(text)

    major, minor, patch = numbers
    low = Version(major or 0, minor or 0, patch or 0)

    if operator in ('>=', '>', '<=', '<'):
        return [(operator, exact or low)]

    if major is None:
        return []

    if operator == '^':
        upper = Version(major + 1, 0, 0) if major else Version(0, (minor or 0) + 1, 0)

        return [('>=', exact or low), ('<', upper)]

    if operator == '~' or minor is None or patch is None:
        upper = Version(major, (minor or 0) + 1, 0) if minor is not None else Version(major + 1, 0, 0)

        return [('>=', exact or low), ('<', upper)]

    return [('=', exact or low)]


def parse_range(text: str) -> List[Tuple[str, Version]]:
    """
    A range as a list of bounds that must all hold.

    Raises:
        ValueError: The range is empty, too long or not valid.
    """

    text = (text or '').strip()

    if not text or len(text) > MAX_RANGE_CHARS:
        raise ValueError(f'a version range is 1 to {MAX_RANGE_CHARS} characters')

    found: List[Tuple[str, Version]] = []

    for part in re.split(r'[,\s]+', re.sub(r'(>=|<=|>|<|=|\^|~)\s+', r'\1', text)):
        if not part or part == '*':
            continue

        match = COMPARATOR.match(part)
        found += bounds(match.group(1) or '=', match.group(2).strip())

    return found


def satisfies(version: str, text: str) -> bool:
    """
    Whether a version is inside a range.

    Args:
        version: Semantic version.
        text: Range.

    Returns:
        True when every bound holds.

    Raises:
        ValueError: The version or the range is not valid.
    """

    value = Version.parse(version)
    checks = {
        '>=': lambda bound: value >= bound,
        '>':  lambda bound: value > bound,
        '<=': lambda bound: value <= bound,
        '<':  lambda bound: value < bound,
        '=':  lambda bound: value == bound,
    }

    return all(checks[operator](bound) for operator, bound in parse_range(text))


def valid_range(text: str) -> bool:
    """
    Whether a text is a valid range.
    """

    try:
        parse_range(text)

    except (ValueError, AttributeError):
        return False

    return True
