"""
Host patterns for upstream TLS verification exceptions.

A pattern is either an exact host (a DNS name or an IP address literal) or
a `*.` suffix pattern. `*.example.com` matches every name below
`example.com` (`a.example.com`, `a.b.example.com`) but not `example.com`
itself; list the apex separately when it needs an exception too. Matching
ignores case, a trailing dot and IPv6 brackets. Nothing else is accepted:
no other wildcards, schemes, ports or paths, so an exception can never be
wider than the researcher wrote.
"""

import ipaddress
import re

from typing import Optional


LABEL = re.compile(r'^(?!-)[a-z0-9_-]{1,63}(?<!-)$')

MAX_HOST_LENGTH = 253


def normalize_host(host: str) -> str:
    """
    Canonical form of a host for comparison.

    Args:
        host: Host name or IP literal, optionally bracketed.

    Returns:
        Lower-case host without brackets or a trailing dot; IP literals in
        their compressed form.
    """

    value = host.strip().lower().strip('[]').rstrip('.')

    try:
        return ipaddress.ip_address(value).compressed

    except ValueError:
        return value


def _valid_name(name: str) -> bool:
    """
    Check a DNS name made of letters, digits, hyphens and underscores.

    Args:
        name: Lower-case name without a trailing dot.

    Returns:
        True when every label is valid and the name is not too long.
    """

    if not name or len(name) > MAX_HOST_LENGTH:
        return False

    return all(LABEL.match(label) for label in name.split('.'))


def normalize_pattern(pattern: str) -> str:
    """
    Validate an exception pattern and return its canonical form.

    Args:
        pattern: Exact host, IP literal or `*.suffix` pattern.

    Returns:
        Canonical pattern.

    Raises:
        ValueError: If the pattern is not one of the accepted forms.
    """

    if not isinstance(pattern, str) or not pattern.strip():
        raise ValueError('A host pattern cannot be empty')

    raw = pattern.strip()

    if raw.startswith('*.'):
        suffix = normalize_host(raw[2:])

        if '*' in suffix or not _valid_name(suffix) or _is_ip(suffix):
            raise ValueError(f'Invalid wildcard pattern {raw!r}: use "*.example.com"')

        return f'*.{suffix}'

    host = normalize_host(raw)

    if _is_ip(host):
        return host

    if '*' in host:
        raise ValueError(f'Invalid pattern {raw!r}: a wildcard is only allowed as a leading "*."')

    if not _valid_name(host):
        raise ValueError(f'Invalid host {raw!r}: give a host name or IP address, without scheme, port or path')

    return host


def _is_ip(value: str) -> bool:
    """
    Whether a value is an IPv4 or IPv6 literal.

    Args:
        value: Normalized host.

    Returns:
        True for IP address literals.
    """

    try:
        ipaddress.ip_address(value)

    except ValueError:
        return False

    return True


def matches(pattern: str, host: str) -> bool:
    """
    Whether a canonical pattern covers a host.

    Args:
        pattern: Canonical pattern from `normalize_pattern`.
        host: Host of the upstream connection.

    Returns:
        True for an exact match or a name below a `*.` suffix.
    """

    value = normalize_host(host)

    if pattern.startswith('*.'):
        return value.endswith(pattern[1:]) and not _is_ip(value)

    return value == pattern


def first_match(patterns, host: str) -> Optional[str]:
    """
    The first pattern that covers a host.

    Args:
        patterns: Canonical patterns.
        host: Host of the upstream connection.

    Returns:
        The matching pattern, or None.
    """

    for pattern in patterns:
        if matches(pattern, host):
            return pattern

    return None
