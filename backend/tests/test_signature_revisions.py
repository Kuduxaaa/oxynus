"""
Signature history: editing a user signature keeps the template it
replaced with its version and SHA-256, an unchanged save adds nothing,
an old template can be restored (keeping the one it replaces), and
built-in signatures refuse restores.
"""

import hashlib

from fastapi.testclient import TestClient


BASE = '/api/v1/signatures'

TEMPLATE = """
id: history-probe
name: History probe
version: '{version}'
author: Lab
severity: low
tags: [lab]
requests:
  - method: GET
    path: ["{{{{BaseURL}}}}/{path}"]
    matchers:
      - type: status
        status: [200]
"""


def template(version: str, path: str) -> str:
    return TEMPLATE.format(version=version, path=path)


def test_edits_are_kept_and_restorable(client: TestClient) -> None:
    first = template('1.0', 'one')
    created = client.post(BASE, json={'template': first})

    assert created.status_code == 201, created.text

    pk = created.json()['id']

    client.patch(f'{BASE}/{pk}', json={'template': template('1.1', 'two')})
    client.patch(f'{BASE}/{pk}', json={'template': template('1.1', 'two')})

    kept = client.get(f'{BASE}/{pk}/revisions').json()

    assert [(row['version'], row['source'], row['actor']) for row in kept] == [('1.0', 'user', 'user')]
    assert kept[0]['template'] == created.json()['template']
    assert kept[0]['checksum'] == hashlib.sha256(kept[0]['template'].encode('utf-8')).hexdigest()

    restored = client.post(f'{BASE}/{pk}/revisions/{kept[0]["id"]}/restore')

    assert restored.status_code == 200, restored.text
    assert '/one' in restored.json()['template']
    assert [row['version'] for row in client.get(f'{BASE}/{pk}/revisions').json()] == ['1.1', '1.0']


def test_builtins_refuse_restores(client: TestClient) -> None:
    builtin = next(row for row in client.get(BASE).json() if row.get('source') == 'builtin')

    assert client.get(f'{BASE}/{builtin["id"]}/revisions').json() == []
    assert client.post(f'{BASE}/{builtin["id"]}/revisions/1/restore').status_code == 409
