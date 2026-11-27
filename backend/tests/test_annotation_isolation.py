"""
Isolation tests: vault A can neither see nor change vault B's tags,
annotations, views or objects, and a vault B tag is refused on a vault A
annotation, batch or view.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import annotate, finding, flow_ids, seed_flows, tag, target, two_vaults, vault_url


def test_vaults_never_share_annotations(client: TestClient) -> None:
    """
    Every route of vault A answers 404 or 422 for vault B's objects,
    tags and views, and vault B's data stays as it was.
    """

    first, second = two_vaults(client)
    theirs_tag = tag(client, second, 'secret')
    theirs_flow = seed_flows(client, second, [{'host': 'b.test'}])[0]
    theirs_target = target(client, second, 'b.test')
    theirs_finding = finding(client, second, theirs_target['id'])
    theirs_view = client.post(f'{vault_url(second)}/views', json={'name': 'B', 'query': {'v': 1}}).json()

    annotate(client, second, 'flow', theirs_flow, bookmarked=True, note='b only', tag_ids=[theirs_tag['id']])

    mine = vault_url(first)

    assert client.get(f'{mine}/tags').json() == []
    assert client.get(f'{mine}/annotations').json() == []
    assert client.get(f'{mine}/annotations', params={'tag': theirs_tag['id']}).json() == []
    assert client.get(f'{mine}/annotations', params={'kind': 'flow', 'ids': [theirs_flow]}).json() == []
    assert client.get(f'{mine}/views').json() == []

    not_found = [
        client.patch(f'{mine}/tags/{theirs_tag["id"]}', json={'name': 'stolen'}),
        client.delete(f'{mine}/tags/{theirs_tag["id"]}'),
        client.get(f'{mine}/annotations/flow/{theirs_flow}'),
        client.put(f'{mine}/annotations/flow/{theirs_flow}', json={'bookmarked': False}),
        client.put(f'{mine}/annotations/target/{theirs_target["id"]}', json={'bookmarked': True}),
        client.put(f'{mine}/annotations/finding/{theirs_finding["id"]}', json={'bookmarked': True}),
        client.patch(f'{mine}/views/{theirs_view["id"]}', json={'name': 'stolen'}),
        client.delete(f'{mine}/views/{theirs_view["id"]}'),
        client.get(f'{mine}/flows', params={'view_id': theirs_view['id']}),
    ]

    assert [response.status_code for response in not_found] == [404] * len(not_found)

    batch = client.post(f'{mine}/annotations/batch', json={'kind': 'flow', 'ids': [theirs_flow], 'bookmarked': False})

    assert batch.status_code == 422
    assert flow_ids(client, first, {'tag': theirs_tag['id']}) == []

    theirs = client.get(f'{vault_url(second)}/annotations/flow/{theirs_flow}').json()

    assert theirs['bookmarked'] is True and theirs['note'] == 'b only' and theirs['tag_ids'] == [theirs_tag['id']]
    assert client.get(f'{vault_url(second)}/tags').json()[0]['name'] == 'secret'
    assert client.get(f'{vault_url(second)}/views').json()[0]['name'] == 'B'


def test_foreign_tags_are_refused_everywhere(client: TestClient) -> None:
    """
    A vault B tag id is refused on a vault A annotation, batch and view,
    and nothing is stored.
    """

    first, second = two_vaults(client)
    foreign = tag(client, second, 'b-tag')
    flow_id = seed_flows(client, first, [{'host': 'a.test'}])[0]
    mine = vault_url(first)

    responses = [
        client.put(f'{mine}/annotations/flow/{flow_id}', json={'tag_ids': [foreign['id']]}),
        client.post(f'{mine}/annotations/batch', json={'kind': 'flow', 'ids': [flow_id], 'add_tag_ids': [foreign['id']]}),
        client.post(f'{mine}/views', json={'name': 'X', 'query': {'v': 1, 'tag_ids': [foreign['id']]}}),
    ]

    assert [response.status_code for response in responses] == [422, 422, 422]
    assert client.get(f'{mine}/annotations').json() == []
    assert client.get(f'{mine}/views').json() == []
    assert client.get(f'{vault_url(second)}/tags').json()[0]['count'] == 0


def test_tag_names_are_per_vault(client: TestClient) -> None:
    """
    Two vaults may each have a tag of the same name.
    """

    first, second = two_vaults(client)

    assert tag(client, first, 'auth')['vault_id'] == first
    assert tag(client, second, 'AUTH')['vault_id'] == second
