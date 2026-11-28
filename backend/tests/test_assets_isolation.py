"""
Assets stay inside their vault: other vaults' assets are not found or
changed, syncs read only the vault's own flows, deleting a vault removes
its inventory, and note references resolve to assets of the note's
vault.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import API, count_rows
from tests.assets_support import assets_url, by_key, create, detail, listing, scoped_vault, shop_flows, sync
from tests.comparer_support import call
from tests.notes_support import create as create_note


def test_assets_of_other_vaults_are_not_reachable(client: TestClient) -> None:
    """
    Every asset route answers 404 for an asset of another vault; bulk
    review ignores foreign ids; graphs never reach across vaults.
    """

    first = scoped_vault(client, 'A', 'a.test')
    second = scoped_vault(client, 'B', 'b.test')
    shop_flows(client, first, host='api.a.test')
    sync(client, first)
    sync(client, second)
    host = by_key(client, first)['subdomain api.a.test']['id']
    url = f'{assets_url(second)}/{host}'

    assert listing(client, second)['total'] == 0
    detail(client, second, host, 404)
    call(client, 'PATCH', url, 404, review='accepted')
    call(client, 'DELETE', url, 404)
    call(client, 'GET', f'{url}/observations', 404)
    call(client, 'PUT', f'{API}/vaults/{second}/annotations/asset/{host}', 404, bookmarked=True)

    assert call(client, 'POST', f'{assets_url(second)}/review', ids=[host], review='ignored')['updated'] == 0
    assert client.get(f'{assets_url(second)}/graph', params={'focus': host}).status_code == 404
    assert by_key(client, first)['subdomain api.a.test']['review'] == 'discovered'


def test_same_key_in_two_vaults_is_two_assets_and_vault_delete_cascades(client: TestClient) -> None:
    """
    Dedup is per vault; deleting a vault removes its assets,
    observations, relations, history and sync state.
    """

    first = scoped_vault(client, 'A', 'a.test')
    second = scoped_vault(client, 'B', 'b.test')
    one = create(client, first, type='domain', value='shared.test')
    two = create(client, second, type='domain', value='shared.test')

    assert one['id'] != two['id'] and one['scope'] == 'out'

    shop_flows(client, first, host='api.a.test')
    sync(client, first)
    call(client, 'DELETE', f'{API}/vaults/{first}', 204)

    assert listing(client, second)['total'] == 1
    assert count_rows(client, 'research_assets') == 1 and count_rows(client, 'asset_relations') == 0
    assert count_rows(client, 'asset_observations') == 1 and count_rows(client, 'asset_sync_states') == 0


def test_notes_reference_assets_of_their_vault(client: TestClient) -> None:
    """
    `[[asset:id]]` resolves to the asset's value in its vault, reads as
    missing elsewhere and after deletion, and the asset lists the note
    among its references.
    """

    first = scoped_vault(client, 'A', 'a.test')
    second = scoped_vault(client, 'B', 'b.test')
    asset = create(client, first, type='endpoint', value='GET https://api.a.test/users/1')
    body = f'Check [[asset:{asset["id"]}]] and [[asset:{asset["id"]}|the users route]]'

    here = create_note(client, first, title='Here', body=body)
    there = create_note(client, second, title='There', body=body)
    backlinks = client.get(f'{API}/vaults/{first}/notes/backlinks', params={'kind': 'asset', 'id': asset['id']}).json()

    assert here['links'][0]['label'] == 'GET https://api.a.test/users/{id}' and here['links'][0]['exists'] is True
    assert there['links'][0]['exists'] is False and [note['id'] for note in backlinks['notes']] == [here['id']]
    assert detail(client, first, asset['id'])['links']['notes'] == 1

    call(client, 'DELETE', f'{assets_url(first)}/{asset["id"]}', 204)

    later = call(client, 'GET', f'{API}/vaults/{first}/notes/{here["id"]}')

    assert later['links'][0]['exists'] is False and later['body'] == body
