"""
Payload isolation and scale tests: vault collections are reachable only
from their own vault's routes, global collections from everywhere; large
collections page with a cursor in bounded time.
"""

import time

from fastapi.testclient import TestClient

from tests.payloads_support import append, base, create, values


def two_vaults(client: TestClient) -> tuple:
    """
    Two independent vaults.
    """

    first = client.post('/api/v1/vaults', json={'name': 'A', 'target_domain': 'a.test'}).json()
    second = client.post('/api/v1/vaults', json={'name': 'B', 'target_domain': 'b.test'}).json()

    return first['id'], second['id']


def test_vault_collections_never_cross_vaults(client: TestClient) -> None:
    """
    Vault B cannot list, read, page, change, import into, export, duplicate
    or delete vault A's collection, and the global tree cannot either.
    """

    first, second = two_vaults(client)
    private = create(client, 'A only', first)
    append(client, private, ['a-secret'], first)
    item_id = client.get(f'{base(first)}/collections/{private["id"]}/items').json()['items'][0]['id']

    for prefix in (base(second), base()):
        url = f'{prefix}/collections/{private["id"]}'

        assert private['id'] not in [item['id'] for item in client.get(f'{prefix}/collections').json()]

        responses = [
            client.get(url),
            client.patch(url, json={'name': 'stolen'}),
            client.get(f'{url}/items'),
            client.post(f'{url}/items', json={'text': 'x'}),
            client.patch(f'{url}/items', json={'items': [{'id': item_id, 'value': 'x'}]}),
            client.patch(f'{url}/items/{item_id}', json={'value': 'x'}),
            client.delete(f'{url}/items/{item_id}'),
            client.post(f'{url}/items/delete', json={'all': True}),
            client.post(f'{url}/items/normalize', json={'trim': True}),
            client.post(f'{url}/import', json={'content': 'x'}),
            client.get(f'{url}/export'),
            client.post(f'{url}/duplicate', json={}),
            client.post(f'{url}/archive'),
            client.delete(url),
            client.post(f'{prefix}/import/preview', json={'content': 'x', 'collection_id': private['id']}),
        ]

        assert [response.status_code for response in responses] == [404] * len(responses)

    assert values(client, private, first) == ['a-secret']
    assert client.get(f'{base(first)}/collections/{private["id"]}').json()['name'] == 'A only'


def test_items_of_other_collections_are_ignored_by_bulk_operations(client: TestClient) -> None:
    """
    Item ids from another collection never change it, even in a reachable
    collection's bulk request.
    """

    first, _second = two_vaults(client)
    mine = create(client, 'Mine', first)
    theirs = create(client, 'Theirs', first)
    append(client, mine, ['m'], first)
    append(client, theirs, ['t'], first)
    foreign = client.get(f'{base(first)}/collections/{theirs["id"]}/items').json()['items'][0]['id']

    assert client.post(f'{base(first)}/collections/{mine["id"]}/items/delete', json={'ids': [foreign]}).json()['affected'] == 0
    assert client.patch(f'{base(first)}/collections/{mine["id"]}/items/{foreign}', json={'value': 'x'}).status_code == 404
    assert client.post(f'{base(first)}/collections/{mine["id"]}/items', json={'text': 'x', 'before_id': foreign}).status_code == 404
    assert values(client, theirs, first) == ['t']


def test_global_collections_are_visible_in_every_vault(client: TestClient) -> None:
    """
    A global collection is listed and usable from both vaults and the
    global tree; a vault's listing can narrow to its own or global ones.
    """

    first, second = two_vaults(client)
    shared = create(client, 'Common')
    own = create(client, 'Own', first)

    append(client, shared, ['from-a'], first)
    append(client, shared, ['from-b'], second)

    assert values(client, shared) == ['from-a', 'from-b']
    assert [item['name'] for item in client.get(f'{base(first)}/collections').json()] == ['Own', 'Common']
    assert [item['name'] for item in client.get(f'{base(second)}/collections').json()] == ['Common']
    assert [item['name'] for item in client.get(f'{base(first)}/collections', params={'visibility': 'vault'}).json()] == ['Own']
    assert [item['name'] for item in client.get(f'{base(first)}/collections', params={'visibility': 'global'}).json()] == ['Common']
    assert [item['name'] for item in client.get(f'{base()}/collections').json()] == ['Common']
    assert create(client, 'Own', second)['vault_id'] == second
    assert own['vault_id'] == first
    assert client.get(f'{base(9999)}/collections').status_code == 404


def test_large_collection_pages_with_a_cursor(client: TestClient, vault: dict) -> None:
    """
    20,000 items are stored in order and paged with a cursor; page reads
    stay fast because no request reads the whole collection.
    """

    collection = create(client, 'Large', vault['id'])
    expected = [f'payload-{n:05d}' for n in range(20_000)]

    started = time.perf_counter()

    for start in range(0, len(expected), 10_000):
        append(client, collection, expected[start:start + 10_000], vault['id'])

    inserted = time.perf_counter() - started
    url = f'{base(vault["id"])}/collections/{collection["id"]}/items'
    seen = []
    starts = []
    cursor = None
    slowest = 0.0

    while True:
        began = time.perf_counter()
        page = client.get(url, params={'limit': 1000, **({'cursor': cursor} if cursor else {})}).json()
        slowest = max(slowest, time.perf_counter() - began)

        starts.append(page['start'])
        seen += [item['value'] for item in page['items']]
        cursor = page['next_cursor']

        if cursor is None:
            break

    assert seen == expected
    assert starts == list(range(0, 20_000, 1000))
    assert page['item_count'] == 20_000
    assert inserted < 30
    assert slowest < 2

    began = time.perf_counter()
    append(client, collection, ['tail'], vault['id'])

    assert time.perf_counter() - began < 2

    began = time.perf_counter()
    export = client.get(f'{base(vault["id"])}/collections/{collection["id"]}/export')

    assert export.text.split('\n') == [*expected, 'tail']
    assert time.perf_counter() - began < 15
