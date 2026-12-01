"""
Plugin catalogs: the user adds a catalog by its https address; entries
show licence, source, publisher, security contact and permissions, with
Phantom's own trust indicators; installing checks the package against
the catalog's SHA-256 and goes through consent like any install.
"""

import hashlib
import json

from typing import Dict, List

import httpx
import pytest

from fastapi.testclient import TestClient

from app.core.plugins.signing import generate, sign
from tests.agent_support import bearer, issue_token
from tests.plugins_support import API, package


CATALOG = 'https://plugins.example.org/catalog.json'
PACKAGE = 'https://plugins.example.org/sample-1.0.0.zip'


class Host:
    """
    Serves a catalog and a package, and records what was asked for.
    """

    def __init__(self, data: bytes, signature: str = None, digest: str = None) -> None:
        self.data = data
        self.asked: List[str] = []
        self.index: Dict = {
            'catalog': 1,
            'name':    'Example catalog',
            'plugins': [{
                'id': 'sample', 'name': 'Sample', 'version': '1.0.0', 'description': 'A sample report format',
                'license': 'MIT', 'source': 'https://git.example.org/sample', 'publisher': 'Example',
                'security': 'security@example.org', 'permissions': ['reports.read'],
                'package': PACKAGE, 'sha256': digest or hashlib.sha256(data).hexdigest(), 'signature': signature,
            }],
        }

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.asked.append(str(request.url))

        if str(request.url) == CATALOG:
            return httpx.Response(200, content=json.dumps(self.index).encode('utf-8'))

        if str(request.url) == PACKAGE:
            return httpx.Response(200, content=self.data)

        return httpx.Response(404)


def serve(client: TestClient, host: Host) -> Host:
    client.app.state.container.catalog_transport = httpx.MockTransport(host)

    return host


def test_a_catalog_lists_entries_with_trust_indicators(client: TestClient) -> None:
    private, public = generate()
    data = package()
    host = serve(client, Host(data, signature=sign(private, hashlib.sha256(data).hexdigest())))

    assert client.get(f'{API}/catalogs').json() == []
    assert client.post(f'{API}/catalogs', json={'url': 'http://plugins.example.org/catalog.json'}).status_code == 422

    added = client.post(f'{API}/catalogs', json={'url': CATALOG})
    entry = added.json()['entries'][0]

    assert added.status_code == 201, added.text
    assert added.json()['name'] == 'Example catalog' and entry['license'] == 'MIT' and entry['security'] == 'security@example.org'
    assert entry['signed_by'] is None and entry['installed_version'] is None
    assert host.asked == [CATALOG] and client.post(f'{API}/catalogs', json={'url': CATALOG}).status_code == 409

    client.post(f'{API}/publishers', json={'name': 'Example', 'public_key': public})

    assert client.get(f'{API}/catalogs').json()[0]['entries'][0]['signed_by'] == 'Example'


def test_install_from_a_catalog_checks_the_digest_and_needs_consent(client: TestClient) -> None:
    private, public = generate()
    data = package()
    serve(client, Host(data, signature=sign(private, hashlib.sha256(data).hexdigest())))
    client.post(f'{API}/publishers', json={'name': 'Example', 'public_key': public})
    catalog = client.post(f'{API}/catalogs', json={'url': CATALOG}).json()

    installed = client.post(f'{API}/catalogs/{catalog["id"]}/install', json={'plugin_id': 'sample'})

    assert installed.status_code == 201, installed.text
    assert installed.json()['enabled'] is False and installed.json()['disabled_reason'] == 'new' and installed.json()['signed_by'] == 'Example'
    assert client.get(f'{API}/catalogs').json()[0]['entries'][0]['installed_version'] == '1.0.0'


def test_a_package_that_is_not_the_published_one_is_refused(client: TestClient) -> None:
    serve(client, Host(package(), digest='0' * 64))
    catalog = client.post(f'{API}/catalogs', json={'url': CATALOG}).json()

    refused = client.post(f'{API}/catalogs/{catalog["id"]}/install', json={'plugin_id': 'sample'})

    assert refused.status_code == 422 and 'SHA-256 differs' in refused.json()['error']['message']
    assert client.get(API).json() == []


@pytest.mark.parametrize('index, reason', [
    ({'catalog': 2, 'name': 'x', 'plugins': []}, 'catalog format'),
    ({'catalog': 1, 'name': 'x', 'plugins': [{'id': 'a'}]}, 'plugins.0'),
])
def test_documents_that_are_not_catalogs_are_refused(client: TestClient, index: dict, reason: str) -> None:
    host = serve(client, Host(package()))
    host.index = index
    refused = client.post(f'{API}/catalogs', json={'url': CATALOG})

    assert refused.status_code == 422 and reason in refused.json()['error']['message']


def test_refresh_keeps_entries_on_failure_and_agents_are_refused(client: TestClient) -> None:
    host = serve(client, Host(package()))
    catalog = client.post(f'{API}/catalogs', json={'url': CATALOG}).json()
    host.index = {'nope': True}
    refreshed = client.post(f'{API}/catalogs/{catalog["id"]}/refresh').json()
    token, _ = issue_token(client, preset='full_access')

    assert refreshed['error'] and len(refreshed['entries']) == 1
    assert client.get(f'{API}/catalogs', headers=bearer(token)).status_code == 403
    assert client.delete(f'{API}/catalogs/{catalog["id"]}').status_code == 204
