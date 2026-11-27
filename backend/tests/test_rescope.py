"""
Changing a vault's scope re-flags the history already stored.
"""

from fastapi.testclient import TestClient

from tests.test_body_export import Lab, lab, replay


def test_scope_change_reflags_history(client: TestClient, vault: dict, lab: Lab) -> None:
    """
    Flows captured in scope become out of scope when the host leaves the
    scope, and come back when it returns; host summaries follow.
    """

    flow = replay(client, vault, f'{lab.url}/plain')

    assert flow['in_scope'] is True

    base = f'/api/v1/vaults/{vault["id"]}'

    assert client.patch(base, json={'scope_rules': {'in': ['example.com'], 'out': []}}).status_code == 200
    assert client.get(f'{base}/flows/{flow["id"]}').json()['in_scope'] is False
    assert client.get(f'{base}/flows/hosts').json()[0]['in_scope'] is False

    assert client.patch(base, json={'scope_rules': {'in': ['127.0.0.0/8'], 'out': []}}).status_code == 200
    assert client.get(f'{base}/flows/{flow["id"]}').json()['in_scope'] is True
    assert client.get(f'{base}/flows', params={'in_scope': 'true'}).json()[0]['id'] == flow['id']


def test_other_vaults_are_untouched(client: TestClient, vault: dict, lab: Lab) -> None:
    """
    Re-flagging is limited to the vault whose scope changed.
    """

    flow = replay(client, vault, f'{lab.url}/plain')
    other = client.post('/api/v1/vaults', json={'name': 'Other', 'target_domain': 'example.org'}).json()

    assert client.patch(f'/api/v1/vaults/{other["id"]}', json={'scope_rules': {'in': ['example.org'], 'out': []}}).status_code == 200
    assert client.get(f'/api/v1/vaults/{vault["id"]}/flows/{flow["id"]}').json()['in_scope'] is True
