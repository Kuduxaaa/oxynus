"""
Scope entries through the API: entries follow the vault's scope rules,
URL prefixes authorise only their path, app entries authorise nothing,
dates apply, agents only narrow, the policy version moves with the
scope in effect, and resolved addresses in excluded networks are refused.
"""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from tests.intruder_support import target_server
from tests.test_mcp import tool, tool_error


def entries_url(vault_id: int) -> str:
    return f'/api/v1/vaults/{vault_id}/scope/entries'


def add(client: TestClient, vault_id: int, status: int = 201, **entry) -> dict:
    response = client.post(entries_url(vault_id), json=entry)

    assert response.status_code == status, response.text

    return response.json()


def replay(client: TestClient, vault_id: int, url: str):
    return client.post(f'/api/v1/vaults/{vault_id}/replay', json={'method': 'GET', 'url': url, 'headers': []})


def test_entries_mirror_the_vault_scope(client: TestClient, vault: dict) -> None:
    listed = client.get(entries_url(vault['id'])).json()

    assert [(item['value'], item['kind'], item['effect'], item['in_effect']) for item in listed] == [('127.0.0.1', 'ip', 'include', True)]

    client.patch(f'/api/v1/vaults/{vault["id"]}', json={'scope_rules': {'in': ['127.0.0.1', 'lab.test'], 'out': ['admin.lab.test']}})
    values = {(item['value'], item['effect']) for item in client.get(entries_url(vault['id'])).json()}

    assert values == {('127.0.0.1', 'include'), ('lab.test', 'include'), ('admin.lab.test', 'exclude')}


def test_url_prefixes_and_app_entries(client: TestClient) -> None:
    vault = client.post('/api/v1/vaults', json={'name': 'Partner', 'target_domain': 'partner.test', 'scope_rules': {'in': ['partner.test'], 'out': []}}).json()
    entries = client.get(entries_url(vault['id'])).json()
    client.delete(f'{entries_url(vault["id"])}/{entries[0]["id"]}')

    with target_server() as server:
        base = f'http://127.0.0.1:{server.port}'
        add(client, vault['id'], value=f'{base}/r/', note='Only the /r/ API is in scope', eligibility='eligible')
        add(client, vault['id'], value='com.example.partner', kind='app', eligibility='eligible')

        inside = replay(client, vault['id'], f'{base}/r/a')
        outside = replay(client, vault['id'], f'{base}/slow?ms=1')

    assert inside.status_code == 200, inside.text
    assert outside.status_code == 422 and outside.json()['error']['code'] == 'out_of_scope'

    scope = client.get(f'/api/v1/vaults/{vault["id"]}').json()['scope_rules']

    assert scope['in_urls'] == [f'{base}/r/'] and scope['in'] == []
    assert client.post(f'/api/v1/vaults/{vault["id"]}/targets', json={'identifier': '127.0.0.1'}).status_code == 201


def test_dates_and_versions(client: TestClient, vault: dict) -> None:
    before = client.get(f'/api/v1/vaults/{vault["id"]}/engagement').json()['policy_version']
    tomorrow = (date.today() + timedelta(days=2)).isoformat()

    later = add(client, vault['id'], value='beta.lab.test', starts_on=tomorrow)

    assert later['in_effect'] is False
    assert 'beta.lab.test' not in client.get(f'/api/v1/vaults/{vault["id"]}').json()['scope_rules']['in']
    assert client.get(f'/api/v1/vaults/{vault["id"]}/engagement').json()['policy_version'] == before

    add(client, vault['id'], value='lab.test')

    assert client.get(f'/api/v1/vaults/{vault["id"]}/engagement').json()['policy_version'] == before + 1
    assert client.patch(f'{entries_url(vault["id"])}/{later["id"]}', json={'starts_on': None}).json()['in_effect'] is True
    assert add(client, vault['id'], status=422, value='*bad.test', kind='wildcard')['error']['code'] == 'invalid_value'


def test_agents_only_narrow(client: TestClient, vault: dict) -> None:
    excluded = tool(client, 'scope_exclude', vault_id=vault['id'], value='10.9.9.9', note='Internal')
    included = add(client, vault['id'], value='lab.test')

    assert excluded['effect'] == 'exclude' and excluded['actor'] == 'agent'
    assert tool_error(client, 'scope_entry_remove', vault_id=vault['id'], entry_id=excluded['id'])['code'] == 'permission_denied'
    assert tool(client, 'scope_entry_remove', vault_id=vault['id'], entry_id=included['id']) == {'removed': included['id']}
    assert [item['value'] for item in tool(client, 'scope_entries', vault_id=vault['id'])['entries'] if item['effect'] == 'exclude'] == ['10.9.9.9']


def test_names_resolving_into_excluded_networks_are_refused(client: TestClient) -> None:
    vault = client.post('/api/v1/vaults', json={'name': 'Local', 'target_domain': 'localhost', 'scope_rules': {'in': ['localhost'], 'out': ['127.0.0.0/8']}}).json()

    with target_server() as server:
        refused = replay(client, vault['id'], f'http://localhost:{server.port}/r/a')

    assert refused.status_code == 422 and refused.json()['error']['code'] == 'out_of_scope'
