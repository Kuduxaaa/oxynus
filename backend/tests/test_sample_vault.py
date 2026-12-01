"""
The sample lab vault: one request builds a scoped vault with a target,
three findings, a linked note and a report draft; a second request is
refused; the vault deletes like any other.
"""

from fastapi.testclient import TestClient

from tests.agent_support import bearer, issue_token


def test_the_sample_vault_is_complete_and_made_once(client: TestClient) -> None:
    response = client.post('/api/v1/vaults/sample')

    assert response.status_code == 201, response.text

    vault = response.json()
    base = f'/api/v1/vaults/{vault["id"]}'
    findings = client.get(f'{base}/findings').json()
    notes = client.get(f'{base}/notes').json()['items']
    reports = client.get(f'{base}/reports').json()

    assert vault['name'] == 'Sample lab' and vault['scope_rules']['in'] == ['lab.localhost', '127.0.0.1']
    assert [item['severity'] for item in findings] == ['high', 'medium', 'low']
    assert findings[0]['standards'][0]['id'] == 'A03:2021' and findings[0]['cvss_score']
    assert notes[0]['title'] == 'Start here: the sample lab'
    assert reports[0]['title'] == 'Sample report: SQL injection'

    note = client.get(f'{base}/notes/{notes[0]["id"]}').json()

    assert all(link['exists'] for link in note['links']) and len(note['links']) == 3

    again = client.post('/api/v1/vaults/sample')

    assert again.status_code == 409 and 'already exists' in again.json()['error']['message']
    assert client.delete(base, params={'confirm': True}).status_code in (200, 204)


def test_agents_cannot_create_the_sample(client: TestClient) -> None:
    token, _ = issue_token(client, preset='full_access')

    assert client.post('/api/v1/vaults/sample', headers=bearer(token)).status_code == 403
