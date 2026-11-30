"""
Evidence requests of findings: a request of the vault is linked once
(again updates the note), listed with its request line, unlinked without
touching the request, refused across vaults, linked by agents with
findings.update, and taken first as report evidence.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import seed_flows, target, vault_url
from tests.test_mcp import tool


def test_link_list_unlink(client: TestClient, vault: dict) -> None:
    host = target(client, vault['id'], '127.0.0.1')
    finding = client.post(f'{vault_url(vault["id"])}/findings', json={'target_id': host['id'], 'title': 'IDOR'}).json()
    first, second = seed_flows(client, vault['id'], [{'path': '/orders/1', 'query': 'v=1'}, {'path': '/orders/2', 'status_code': 403}])
    url = f'{vault_url(vault["id"])}/findings/{finding["id"]}/requests'

    assert client.post(url, json={'flow_id': first, 'note': 'my order'}).status_code == 200
    client.post(url, json={'flow_id': first, 'note': 'my own order'})
    rows = tool(client, 'finding_request_link', vault_id=vault['id'], finding_id=finding['id'], flow_id=second, note='other user, refused')['requests']

    assert [(row['flow_id'], row['note'], row['actor'], row['method'], row['status_code']) for row in rows] == [(first, 'my own order', 'user', 'GET', 200), (second, 'other user, refused', 'agent', 'GET', 403)]
    assert rows[0]['url'] == 'https://app.test/orders/1?v=1'

    assert client.delete(f'{url}/{first}').json()[0]['flow_id'] == second
    assert client.delete(f'{url}/{first}').status_code == 404
    assert client.get(f'{vault_url(vault["id"])}/flows/{first}').status_code == 200

    other = client.post('/api/v1/vaults', json={'name': 'Other', 'target_domain': 'other.test'}).json()
    [foreign] = seed_flows(client, other['id'], [{'path': '/x'}])

    assert client.post(url, json={'flow_id': foreign}).status_code == 404


def test_reports_take_linked_requests_as_evidence(client: TestClient, vault: dict) -> None:
    host = target(client, vault['id'], '127.0.0.1')
    finding = client.post(f'{vault_url(vault["id"])}/findings', json={'target_id': host['id'], 'title': 'IDOR', 'severity': 'high'}).json()
    [flow] = seed_flows(client, vault['id'], [{'path': '/orders/2'}])

    client.post(f'{vault_url(vault["id"])}/findings/{finding["id"]}/requests', json={'flow_id': flow})

    report = client.post(f'{vault_url(vault["id"])}/reports', json={'title': 'R', 'template': 'bug_bounty', 'finding_ids': [finding['id']]}).json()
    section = next(item for item in report['sections'] if item['kind'] == 'finding')

    assert section['evidence_flow_ids'] == [flow]
