"""
Scope policy.

A pure, dependency-free implementation of vault scope rules shared by every
layer that must enforce scope: services (target creation, scan start), the
engines' HTTP client, and the proxy. Patterns are exact hosts, `*.`
suffixes, IP literals or CIDR ranges (`app.core.scope_patterns`), matched
against the bare host; out-of-scope patterns always win over in-scope
ones.

Vaults saved by older versions may hold patterns that are no longer
accepted, such as `*example.com`. They stay conservative: an invalid
in-scope pattern matches nothing (scope can only shrink), while an invalid
out-of-scope pattern keeps its old shell-wildcard match (exclusions are
never dropped).
"""

import fnmatch

from dataclasses import dataclass, field
from typing import Any, Iterable, List, Mapping, Tuple
from urllib.parse import urlsplit

from app.core.scope_patterns import is_valid_scope_pattern, normalize_host, normalize_scope_pattern, pattern_matches


def extract_host(value: str) -> str:
    """
    Reduce a URL, host:port or bare hostname to a normalized host.

    Args:
        value: Anything a user may type as a target (URL, host, wildcard).

    Returns:
        Lower-cased host without scheme, credentials, port, path or trailing dot.
    """

    candidate = value.strip()

    if '://' not in candidate:
        candidate = f'//{candidate}'

    host = (urlsplit(candidate).hostname or '').rstrip('.').lower()

    return _to_ascii(host)


def _to_ascii(host: str) -> str:
    """
    Convert an internationalised host name to its punycode form.

    Patterns and hosts are compared in the same (ASCII) form, so a Unicode
    out-of-scope pattern cannot be bypassed by the punycode spelling.

    Args:
        host: Lower-cased host, possibly with wildcards.

    Returns:
        ASCII host; the input unchanged if it cannot be encoded.
    """

    if host.isascii():
        return host

    labels = []

    for label in host.split('.'):
        try:
            labels.append(label if label.isascii() else label.encode('idna').decode('ascii'))

        except UnicodeError:
            return host

    return '.'.join(labels)


def _as_list(patterns: Any) -> List[str]:
    """
    Normalize a scope pattern field into a list of clean patterns.

    Args:
        patterns: A string, an iterable of strings, or None.

    Returns:
        Lower-cased, stripped, non-empty patterns.
    """

    if not patterns:
        return []

    if isinstance(patterns, str):
        patterns = [patterns]

    return [_to_ascii(p.strip().lower()) for p in patterns if p and p.strip()]


@dataclass(frozen=True)
class ScopePolicy:
    """
    Immutable in/out scope rules for one vault.

    Attributes:
        include: Patterns that put a host in scope.
        exclude: Patterns that take a host out of scope (take precedence).
    """

    include: Tuple[str, ...] = field(default_factory=tuple)
    exclude: Tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def from_rules(cls, rules: Mapping[str, Any] | None) -> 'ScopePolicy':
        """
        Build a policy from the `{"in": [...], "out": [...]}` JSON shape.

        Args:
            rules: Scope rules as stored on a vault.

        Returns:
            ScopePolicy instance.
        """

        rules = rules or {}

        return cls(
            include = tuple(_as_list(rules.get('in'))),
            exclude = tuple(_as_list(rules.get('out'))),
        )

    def allows(self, value: str) -> bool:
        """
        Check whether a URL or host is in scope.

        Args:
            value: URL, host or wildcard identifier.

        Returns:
            True when the host matches an include pattern and no exclude
            pattern.
        """

        host = extract_host(value)

        if not host:
            return False

        host = normalize_host(host)

        if any(_excludes(pattern, host) for pattern in self.exclude):
            return False

        return any(_includes(pattern, host) for pattern in self.include)

    def filter(self, values: Iterable[str]) -> List[str]:
        """
        Keep only the values that are in scope.

        Args:
            values: URLs or hosts.

        Returns:
            In-scope values in their original order.
        """

        return [value for value in values if self.allows(value)]


def _includes(pattern: str, host: str) -> bool:
    """
    Whether an in-scope pattern covers a host; invalid patterns never do.

    Args:
        pattern: Stored pattern.
        host: Normalized host.

    Returns:
        True when the pattern is valid and covers the host.
    """

    if not is_valid_scope_pattern(pattern):
        return False

    return pattern_matches(normalize_scope_pattern(pattern), host)


def _excludes(pattern: str, host: str) -> bool:
    """
    Whether an out-of-scope pattern covers a host; invalid legacy patterns
    keep their shell-wildcard match.

    Args:
        pattern: Stored pattern.
        host: Normalized host.

    Returns:
        True when the pattern covers the host.
    """

    if not is_valid_scope_pattern(pattern):
        return fnmatch.fnmatchcase(host, pattern)

    return pattern_matches(normalize_scope_pattern(pattern), host)
