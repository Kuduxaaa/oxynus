"""
Note folder tests: the tree, sibling names, moves, depth and deletes
that keep every note.
"""

from concurrent.futures import ThreadPoolExecutor

import pytest

from fastapi.testclient import TestClient

from tests.notes_support import create, folder, notes_url, read


def folders(client: TestClient, vault_id: int) -> dict:
    """
    The vault's folders by name.
    """

    return {item['name']: item for item in client.get(f'{notes_url(vault_id)}/folders').json()}


def test_tree_names_and_counts(client: TestClient, vault: dict) -> None:
    """
    Folders nest by parent; names are unique among siblings regardless of
    case but may repeat elsewhere; counts are direct active notes.
    """

    recon = folder(client, vault['id'], 'Recon')
    api = folder(client, vault['id'], 'api', parent_id=recon['id'])
    clash = folder(client, vault['id'], 'recon', status=409)

    folder(client, vault['id'], 'api')
    create(client, vault['id'], folder_id=api['id'])
    archived = create(client, vault['id'], folder_id=api['id'])
    client.post(f'{notes_url(vault["id"])}/{archived["id"]}/archive')

    listed = client.get(f'{notes_url(vault["id"])}/folders').json()

    assert clash['error']['code'] == 'conflict'
    assert [(item['name'], item['parent_id']) for item in listed] == [('api', recon['id']), ('api', None), ('Recon', None)]
    assert [item['note_count'] for item in listed] == [1, 0, 0]
    assert client.post(f'{notes_url(vault["id"])}/folders', json={'name': 'a/b'}).status_code == 422
    assert folder(client, vault['id'], 'x', parent_id=4242, status=404)['error']['code'] == 'not_found'


def test_rename_and_move(client: TestClient, vault: dict) -> None:
    """
    A folder renames and moves with its contents; it cannot move inside
    itself or onto a sibling's name.
    """

    recon = folder(client, vault['id'], 'recon')
    api = folder(client, vault['id'], 'api', parent_id=recon['id'])
    other = folder(client, vault['id'], 'other')
    url = f'{notes_url(vault["id"])}/folders'

    renamed = client.patch(f'{url}/{api["id"]}', json={'name': 'API v2'}).json()
    moved = client.patch(f'{url}/{api["id"]}', json={'parent_id': other['id']}).json()
    loop = client.patch(f'{url}/{recon["id"]}', json={'parent_id': recon['id']})
    top = client.patch(f'{url}/{api["id"]}', json={'parent_id': None}).json()

    folder(client, vault['id'], 'inner', parent_id=api['id'])
    nested = client.patch(f'{url}/{api["id"]}', json={'parent_id': folders(client, vault['id'])['inner']['id']})
    taken = client.patch(f'{url}/{api["id"]}', json={'name': 'RECON'})

    assert renamed['name'] == 'API v2' and moved['parent_id'] == other['id'] and top['parent_id'] is None
    assert loop.status_code == 422 and nested.status_code == 422 and taken.status_code == 409


def test_depth_is_bounded(client: TestClient, vault: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Folders nest at most eight levels; a move that would go deeper is
    refused too; so is a folder past the vault bound.
    """

    parent = None

    for level in range(8):
        parent = folder(client, vault['id'], f'level {level}', parent_id=parent)['id']

    deep = folder(client, vault['id'], 'too deep', parent_id=parent, status=422)
    branch = folder(client, vault['id'], 'branch')
    folder(client, vault['id'], 'leaf', parent_id=branch['id'])
    move = client.patch(f'{notes_url(vault["id"])}/folders/{branch["id"]}', json={'parent_id': parent})

    assert deep['error']['details'] == {'field': 'parent_id', 'limit': 8}
    assert move.status_code == 422

    monkeypatch.setattr('app.services.notes.folder_service.MAX_FOLDERS_PER_VAULT', 10)

    assert folder(client, vault['id'], 'one more', status=422)['error']['details'] == {'limit': 10}


def test_delete_moves_contents_to_the_parent(client: TestClient, vault: dict) -> None:
    """
    Deleting a folder keeps its notes and subfolders, one level up; a
    subfolder whose name the parent already uses blocks the delete.
    """

    recon = folder(client, vault['id'], 'recon')
    api = folder(client, vault['id'], 'api', parent_id=recon['id'])
    deep = folder(client, vault['id'], 'deep', parent_id=api['id'])
    note = create(client, vault['id'], title='Kept', folder_id=api['id'])
    url = f'{notes_url(vault["id"])}/folders'

    assert client.delete(f'{url}/{api["id"]}').status_code == 204
    assert read(client, vault['id'], note['id'])['folder_id'] == recon['id']
    assert folders(client, vault['id'])['deep']['parent_id'] == recon['id']

    folder(client, vault['id'], 'deep')
    blocked = client.delete(f'{url}/{recon["id"]}')

    assert blocked.status_code == 409 and blocked.json()['error']['details'] == {'field': 'name', 'names': ['deep']}
    assert client.patch(f'{url}/{deep["id"]}', json={'name': 'deeper'}).status_code == 200
    assert client.delete(f'{url}/{recon["id"]}').status_code == 204
    assert read(client, vault['id'], note['id'])['folder_id'] is None


def test_concurrent_creates_with_one_name_keep_one(client: TestClient, vault: dict) -> None:
    """
    Two requests creating the same folder name at the same moment end
    with one folder and one conflict, never two folders.
    """

    url = f'/api/v1/vaults/{vault["id"]}/notes/folders'

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = sorted(pool.map(lambda _: client.post(url, json={'name': 'Recon'}).status_code, range(4)))

    names = [item['name'] for item in client.get(url).json() if item['name'].lower() == 'recon']

    assert codes == [201, 409, 409, 409]
    assert names == ['Recon']
