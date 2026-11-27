"""
Vault isolation of Repeater tabs and sends: nothing of one vault is
reachable, listed or changed through another.
"""

from fastapi.testclient import TestClient

from tests.intruder_support import target_server
from tests.repeater_support import API, create, listing, sends, stored_tab, tabs_url, target_tab, verb
from tests.test_intruder_api import seed_flow


def test_tabs_and_sends_stay_in_their_vault(client: TestClient, vault: dict) -> None:
    """
    Every tab and send route answers 404 for another vault's ids, its
    flows cannot seed a tab, and reorder refuses foreign ids.
    """

    other = client.post(f'{API}/vaults', json={'name': 'Other', 'target_domain': '127.0.0.1'}).json()
    flow_id = seed_flow(client, vault['id'])

    with target_server() as target:
        tab = target_tab(client, vault['id'], target)
        send = verb(client, vault['id'], tab['id'], 'send')['send']

    mine = create(client, other['id'])
    foreign = f'{tabs_url(other["id"])}/{tab["id"]}'
    crossed = f'{tabs_url(vault["id"])}/{tab["id"]}/sends/{send["id"]}'

    statuses = [
        client.get(foreign).status_code,
        client.patch(foreign, json={'name': 'x'}).status_code,
        client.post(f'{foreign}/duplicate').status_code,
        client.post(f'{foreign}/close').status_code,
        client.post(f'{foreign}/reopen').status_code,
        client.post(f'{foreign}/send').status_code,
        client.post(f'{foreign}/cancel').status_code,
        client.get(f'{foreign}/sends').status_code,
        client.get(f'{foreign}/sends/{send["id"]}').status_code,
        client.patch(f'{foreign}/sends/{send["id"]}', json={'note': 'x'}).status_code,
        client.post(f'{foreign}/sends/{send["id"]}/restore').status_code,
        client.get(f'{tabs_url(other["id"])}/{mine["id"]}/sends/{send["id"]}').status_code,
        client.delete(foreign).status_code,
        client.post(tabs_url(other['id']), json={'flow_id': flow_id}).status_code,
    ]

    reorder = client.post(f'{tabs_url(other["id"])}/reorder', json={'ids': [mine['id'], tab['id']]})

    assert statuses == [404] * 14
    assert reorder.status_code == 422 and reorder.json()['error']['details']['unknown'] == [tab['id']]
    assert [item['id'] for item in listing(client, other['id'])] == [mine['id']]
    assert [item['id'] for item in listing(client, vault['id'])] == [tab['id']]
    assert stored_tab(client, tab['id']).name is None and stored_tab(client, tab['id']).closed_at is None
    assert client.get(crossed).json()['note'] is None and sends(client, vault['id'], tab['id'])['items'][0]['id'] == send['id']
    assert client.get(f'{tabs_url(999999)}').status_code == 404
