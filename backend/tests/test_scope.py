"""
Scope policy unit tests.
"""

import pytest

from app.core.scope import ScopePolicy, extract_host


POLICY = ScopePolicy.from_rules({'in': ['example.com', '*.example.com'], 'out': ['dev.example.com']})


@pytest.mark.parametrize('value, host', [
    ('https://API.Example.com:8443/path?q=1', 'api.example.com'),
    ('example.com.', 'example.com'),
    ('*.example.com', '*.example.com'),
    ('user:pass@example.com', 'example.com'),
    ('', ''),
])
def test_extract_host(value: str, host: str) -> None:
    """
    Hosts are normalised from URLs, host:port and wildcard identifiers.
    """

    assert extract_host(value) == host


@pytest.mark.parametrize('value, allowed', [
    ('example.com', True),
    ('https://api.example.com/x', True),
    ('dev.example.com', False),
    ('example.com.evil.com', False),
    ('evil.com', False),
    ('', False),
])
def test_scope_policy(value: str, allowed: bool) -> None:
    """
    Out-of-scope patterns win and look-alike domains are rejected.
    """

    assert POLICY.allows(value) is allowed
