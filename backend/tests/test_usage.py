"""
Workspace usage: what each vault holds and did, with totals; agents
cannot read it.
"""

from fastapi.testclient import TestClient

from tests.agent_support import bearer, issue_token
from tests.reports_support import finding, target


def test_usage_counts_each_vault_and_the_totals(client: TestClient, vault: dict) -> None:
    host = target(client, vault['id'], '127.0.0.1')
    finding(client, vault['id'], host['id'], title='One', severity='low')
    finding(client, vault['id'], host['id'], title='Two', severity='high')

    usage = client.get('/api/v1/system/usage', params={'days': 7}).json()
    row = next(item for item in usage['vaults'] if item['vault_id'] == vault['id'])

    assert usage['days'] == 7 and row['findings'] == 2 and row['flows'] == 0 and row['scans'] == 0
    assert usage['model_tokens'] == 0 and usage['estimated_cost'] == 0 and usage['body_store_bytes'] >= 0
    assert client.get('/api/v1/system/usage', params={'days': 0}).status_code == 422


def test_agents_cannot_read_usage(client: TestClient) -> None:
    token, _ = issue_token(client, preset='full_access')

    assert client.get('/api/v1/system/usage', headers=bearer(token)).status_code == 403
