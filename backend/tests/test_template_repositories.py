"""
Template repositories: adding one stages its bundle for review without
installing anything; approval installs only the reviewed digest; a
changed bundle waits for review again and its changes (added, changed,
removed, invalid, conflicting) are listed; managed signatures are
read-only; HTTPS only; agents are refused.
"""

import json

from typing import Any, Dict, List

import httpx

from fastapi.testclient import TestClient

from tests.agent_support import issue_token


BASE = '/api/v1/template-repositories'

URL = 'https://templates.lab.test/bundle.json'


def template(identifier: str, word: str) -> str:
    return f"""id: {identifier}
name: {identifier} check
version: 1.0
author: lab
severity: low

requests:
  - method: GET
    path:
      - "/"
    matchers:
      - type: word
        words:
          - "{word}"
"""


class Server:
    def __init__(self) -> None:
        self.bundle: Dict[str, Any] = {}

    def set(self, version: str, templates: List[Dict[str, str]]) -> None:
        self.bundle = {'name': 'Lab', 'version': version, 'templates': templates}

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(lambda request: httpx.Response(200, content=json.dumps(self.bundle).encode()))


def test_bundles_are_reviewed_pinned_and_updated(client: TestClient) -> None:
    server = Server()
    server.set('1.0', [{'path': 'a.yaml', 'content': template('lab-a', 'alpha')}, {'path': 'b.yaml', 'content': template('lab-b', 'beta')}])
    client.app.state.container.template_transport = server.transport()

    added = client.post(BASE, json={'name': 'Lab', 'url': URL})

    assert added.status_code == 201, added.text

    repository = added.json()

    assert repository['status'] == 'review' and repository['installed'] == 0
    assert [item['id'] for item in repository['pending']['review']['added']] == ['lab-a', 'lab-b']
    assert not any(row['signature_id'] == 'lab-a' for row in client.get('/api/v1/signatures').json())

    digest = repository['pending']['sha256']

    assert client.post(f'{BASE}/{repository["id"]}/approve', json={'sha256': '0' * 64}).status_code == 409

    approved = client.post(f'{BASE}/{repository["id"]}/approve', json={'sha256': digest}).json()

    assert (approved['status'], approved['pinned_sha256'], approved['installed']) == ('current', digest, 2)

    installed = {row['signature_id']: row for row in client.get('/api/v1/signatures').json()}

    assert installed['lab-a']['is_active'] is True
    assert client.patch(f'/api/v1/signatures/{installed["lab-a"]["id"]}', json={'template': template('lab-a', 'mine')}).status_code == 409
    assert client.post(f'{BASE}/{repository["id"]}/check').json()['status'] == 'current'

    server.set('1.1', [
        {'path': 'a.yaml', 'content': template('lab-a', 'alpha-two')},
        {'path': 'c.yaml', 'content': template('lab-c', 'gamma')},
        {'path': 'bad.yaml', 'content': 'id: broken\\ninfo: {}'},
    ])

    review = client.post(f'{BASE}/{repository["id"]}/check').json()['pending']['review']

    assert [item['path'] for item in review['changed']] == ['a.yaml']
    assert [item['path'] for item in review['added']] == ['c.yaml']
    assert [item['path'] for item in review['removed']] == ['b.yaml']
    assert [item['path'] for item in review['invalid']] == ['bad.yaml']

    updated = client.post(f'{BASE}/{repository["id"]}/check').json()
    client.post(f'{BASE}/{repository["id"]}/approve', json={'sha256': updated['pending']['sha256']})

    after = {row['signature_id']: row for row in client.get('/api/v1/signatures').json()}

    assert after['lab-b']['is_active'] is False
    assert 'lab-c' in after and 'broken' not in after
    assert len(client.get(f'/api/v1/signatures/{after["lab-a"]["id"]}/revisions').json()) == 1


def test_conflicts_http_and_agents(client: TestClient) -> None:
    server = Server()
    client.post('/api/v1/signatures', json={'template': template('mine', 'x')})
    server.set('1', [{'path': 'mine.yaml', 'content': template('mine', 'y')}])
    client.app.state.container.template_transport = server.transport()

    assert client.post(BASE, json={'name': 'Plain', 'url': 'http://templates.lab.test/b.json'}).status_code == 422

    staged = client.post(BASE, json={'name': 'Clash', 'url': URL}).json()

    assert [item['id'] for item in staged['pending']['review']['conflicts']] == ['mine']

    mismatch = client.post(BASE, json={'name': 'Pinned', 'url': URL, 'sha256': 'a' * 64}).json()

    assert mismatch['status'] == 'mismatch'

    token, _ = issue_token(client, preset='full_access')

    assert client.get(BASE, headers={'Authorization': f'Bearer {token}'}).status_code in (401, 403)
