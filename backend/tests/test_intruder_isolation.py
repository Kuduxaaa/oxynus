"""
Intruder vault isolation: attacks of one vault are not reachable from
another, payload collections follow the payload reachability rules, and
deleting a vault stops and removes its running attacks.
"""

import time

from fastapi.testclient import TestClient

from tests.intruder_support import API, action, attacks_url, create, results, seed_results, target_server, template, wait_for
from tests.payloads_support import append, create as create_collection
from tests.test_intruder_api import seed_flow


def other_vault(client: TestClient) -> dict:
    """
    A second vault scoped to 127.0.0.1.
    """

    return client.post(f'{API}/vaults', json={'name': 'Other', 'target_domain': '127.0.0.1'}).json()


def test_attacks_of_another_vault_are_not_found(client: TestClient, vault: dict) -> None:
    """
    Every route of an attack answers 404 through another vault.
    """

    other = other_vault(client)
    attack_id = seed_results(client, vault['id'], [{'idx': 0}])
    base = f'{attacks_url(other["id"])}/{attack_id}'

    responses = [
        client.get(base),
        client.patch(base, json={'name': 'x'}),
        client.post(f'{base}/estimate'),
        client.post(f'{base}/start'),
        client.post(f'{base}/pause'),
        client.post(f'{base}/cancel'),
        client.get(f'{base}/results'),
        client.get(f'{base}/results/0'),
        client.post(f'{base}/results/0/save'),
        client.get(f'{base}/results/export'),
        client.delete(base),
    ]

    assert [response.status_code for response in responses] == [404] * len(responses)
    assert client.get(attacks_url(other['id'])).json() == []
    assert client.get(f'{attacks_url(vault["id"])}/{attack_id}').status_code == 200


def test_collections_follow_the_payload_reachability_rules(client: TestClient, vault: dict) -> None:
    """
    An attack reads its vault's collections and global ones; a collection
    of another vault is not found, at create and at start.
    """

    other = other_vault(client)
    foreign = create_collection(client, 'Foreign', other['id'])
    mine = create_collection(client, 'Mine', vault['id'])
    shared = create_collection(client, 'Shared')
    append(client, mine, ['a'], vault['id'])
    append(client, shared, ['b'])

    def attack(collection: dict, status: int = 201) -> dict:
        """
        A draft reading one collection.
        """

        return create(
            client, vault['id'], None, status, scheme='http', host='127.0.0.1', port=9, template=template('/§x§'),
            payload_sets=[{'source': {'kind': 'collection', 'collection_id': collection['id']}}],
        )

    assert attack(foreign, 404)['error']['code'] == 'not_found'
    assert attack(mine)['total'] == 1 and attack(shared)['total'] == 1

    draft = attack(mine)
    client.delete(f'{API}/vaults/{vault["id"]}/payloads/collections/{mine["id"]}')

    assert action(client, vault['id'], draft['id'], 'start', 404)['error']['code'] == 'not_found'


def test_deleting_a_vault_stops_its_running_attacks(client: TestClient, vault: dict) -> None:
    """
    Deleting the vault removes its attacks; the run notices and stops
    sending.
    """

    with target_server() as target:
        attack = create(
            client, vault['id'], target, template=template('/slow?ms=150&i=§0§'),
            payload_sets=[{'source': {'kind': 'numbers', 'start': 0, 'stop': 99}}], options={'concurrency': 1, 'rate': 50},
        )

        action(client, vault['id'], attack['id'], 'start')
        wait_for(client, vault['id'], attack['id'], lambda item: item['sent'] >= 1)

        assert client.delete(f'{API}/vaults/{vault["id"]}').status_code == 204

        time.sleep(0.6)
        count = len(target.received)
        time.sleep(0.6)

        assert len(target.received) == count < 20


def test_payloads_lifted_from_traffic_are_flagged_captured(client: TestClient, vault: dict) -> None:
    """
    Values of collection items that came from a flow carry `captured`, so
    agents and exports can mask them whole.
    """

    flow_id = seed_flow(client, vault['id'])
    collection = create_collection(client, 'Lifted', vault['id'])
    append(client, collection, ['typed'], vault['id'])
    append(client, collection, ['sid=s3cr3t'], vault['id'], source={'kind': 'flow', 'id': flow_id, 'part': 'request'})

    with target_server() as target:
        attack = create(client, vault['id'], target, template=template('/§x§'), payload_sets=[{'source': {'kind': 'collection', 'collection_id': collection['id']}}])
        action(client, vault['id'], attack['id'], 'start')
        wait_for(client, vault['id'], attack['id'], lambda item: item['status'] == 'completed' and not item['active'])

    found = [row['payloads'][0] for row in results(client, vault['id'], attack['id'])]

    assert found == [{'position': '1', 'value': 'typed', 'captured': False}, {'position': '1', 'value': 'sid=s3cr3t', 'captured': True}]
