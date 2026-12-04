"""
DNS resolution of a vault's names: in-scope domains and subdomains are
resolved through the system resolver, the addresses become discovered IP
assets linked to their names, unresolvable names are reported, and names
out of scope or not in the vault are not asked.
"""

import asyncio

from typing import Dict, List, Optional, Tuple

import pytest

from fastapi.testclient import TestClient

from app.services.assets import resolve as resolver


ANSWERS: Dict[str, Tuple[Optional[str], List[str]]] = {
    'app.example.com':  ('edge.cdn.example.net', ['203.0.113.7', '2001:db8::7']),
    'api.example.com':  (None, ['203.0.113.8']),
}


@pytest.fixture(autouse=True)
def fake_resolver(monkeypatch: pytest.MonkeyPatch) -> List[str]:
    asked: List[str] = []

    def lookup(name: str) -> Tuple[Optional[str], List[str]]:
        asked.append(name)

        return ANSWERS.get(name, (None, []))

    monkeypatch.setattr(resolver, 'lookup', lookup)

    return asked


def test_records_from_answers() -> None:
    result = asyncio.run(resolver.resolve(['app.example.com', 'api.example.com', 'gone.example.com']))

    assert result.resolved == ['app.example.com', 'api.example.com']
    assert result.failed == ['gone.example.com']
    assert result.zone == [
        'app.example.com. CNAME edge.cdn.example.net.',
        'edge.cdn.example.net. A 203.0.113.7',
        'edge.cdn.example.net. AAAA 2001:db8::7',
        'api.example.com. A 203.0.113.8',
    ]


def test_resolving_a_vault_imports_addresses(client: TestClient, fake_resolver: List[str]) -> None:
    vault = client.post('/api/v1/vaults', json={'name': 'Resolve', 'target_domain': 'example.com'}).json()
    imported = client.post(f'/api/v1/vaults/{vault["id"]}/assets/import', json={
        'format':  'csv',
        'content': 'type,value\nsubdomain,api.example.com\nsubdomain,gone.example.com\ndomain,other.org\n',
        'dry_run': False,
    })

    assert imported.status_code == 200, imported.text

    result = client.post(f'/api/v1/vaults/{vault["id"]}/assets/resolve', json={}).json()

    assert 'other.org' not in fake_resolver
    assert result['resolved'] == ['api.example.com']
    assert 'gone.example.com' in result['failed']
    assert result['imported']['assets'] >= 2

    values = {item['value'] for item in client.get(f'/api/v1/vaults/{vault["id"]}/assets', params={'type': 'ip'}).json()['items']}

    assert '203.0.113.8' in values

    only = client.post(f'/api/v1/vaults/{vault["id"]}/assets/resolve', json={'names': ['api.example.com', 'not-in-vault.example.com']}).json()

    assert only['resolved'] == ['api.example.com']
    assert 'not-in-vault.example.com' not in fake_resolver


def test_find_subdomains_skips_wildcards_and_imports_hits(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Labels that resolve under an in-scope domain are imported; a domain
    that answers for a random label is reported as wildcard and skipped;
    out-of-scope domains are not searched.
    """

    asked: List[str] = []

    def lookup(name: str) -> Tuple[Optional[str], List[str]]:
        asked.append(name)

        if name.endswith('.wild.example.com') or name in ('dev.example.com', 'api.example.com'):
            return None, ['203.0.113.9']

        return None, []

    monkeypatch.setattr(resolver, 'lookup', lookup)

    vault = client.post('/api/v1/vaults', json={'name': 'Subs', 'target_domain': 'example.com'}).json()
    client.put(f'/api/v1/vaults/{vault["id"]}/scope', json={'in_scope': ['example.com', '*.example.com', 'wild.example.com']})
    client.post(f'/api/v1/vaults/{vault["id"]}/assets/import', json={'format': 'csv', 'content': 'type,value\ndomain,example.com\ndomain,other.org\n', 'dry_run': False})

    result = client.post(f'/api/v1/vaults/{vault["id"]}/assets/subdomains', json={}).json()

    assert result['domains'] == ['example.com']
    assert sorted(result['found']) == ['api.example.com', 'dev.example.com']
    assert result['tried'] > 100
    assert not any(name.endswith('other.org') for name in asked)

    values = {item['value'] for item in client.get(f'/api/v1/vaults/{vault["id"]}/assets', params={'type': 'subdomain'}).json()['items']}

    assert {'api.example.com', 'dev.example.com'} <= values


def test_wildcard_domain_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resolver, 'lookup', lambda name: (None, ['198.51.100.1']))

    result = asyncio.run(resolver.discover(['wild.test'], ['www', 'api']))

    assert result.wildcard == ['wild.test']
    assert result.found == [] and result.tried == 0
