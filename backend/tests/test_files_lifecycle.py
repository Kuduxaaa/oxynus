"""
File lifecycle tests: trash, restore (with a taken name), purge and
emptying the trash with their storage effects, statistics, starter
folders, folder deletion, vault deletion and the start-up sweep.
"""

from fastapi.testclient import TestClient

from app.core.files import reference, sweep
from tests.files_support import PNG, create, files_url, folder, get, listing, objects, patch, post, storage, upload


def trash(client: TestClient, vault_id: int, file_id: int, status: int = 200) -> dict:
    """
    Move a file to the trash.
    """

    response = client.delete(f'{files_url(vault_id)}/{file_id}')

    assert response.status_code == status, response.text

    return response.json()


def test_trash_and_restore(client: TestClient, vault: dict) -> None:
    """
    Trashed files leave every list but the trash, refuse changes, and come
    back under a free name when theirs was taken.
    """

    file = create(client, vault['id'], name='a.txt', text='one')
    trashed = trash(client, vault['id'], file['id'])

    assert trashed['state'] == 'trashed' and listing(client, vault['id'], state='all') == []
    assert listing(client, vault['id'], state='trashed') == ['a.txt']
    assert patch(client, vault['id'], file['id'], status=409, name='b.txt')['error']['details'] == {'reason': 'trashed'}
    assert trash(client, vault['id'], file['id'], status=409)['error']['code'] == 'invalid_state'

    create(client, vault['id'], name='A.txt', text='new')

    restored = post(client, vault['id'], file['id'], '/restore')

    assert restored['state'] == 'active' and restored['name'] == 'a (2).txt'
    assert post(client, vault['id'], file['id'], '/restore', status=409)['error']['details'] == {'reason': 'not_trashed'}


def test_purge_removes_rows_and_unshared_bytes(client: TestClient, vault: dict) -> None:
    """
    Only trashed files are purged; bytes another file still references
    stay until that file goes too.
    """

    file = upload(client, vault['id'], 'shot.png', PNG)
    copy = post(client, vault['id'], file['id'], '/duplicate', status=201)

    assert post(client, vault['id'], file['id'], '/purge', status=409)['error']['details'] == {'reason': 'not_trashed'}

    trash(client, vault['id'], file['id'])
    post(client, vault['id'], file['id'], '/purge', status=204)

    assert get(client, vault['id'], file['id'], status=404)['error']['code'] == 'not_found'
    assert len(objects(client, vault['id'])) == 1

    trash(client, vault['id'], copy['id'])

    emptied = client.delete(f'{files_url(vault["id"])}/trash').json()

    assert emptied == {'purged': 1} and objects(client, vault['id']) == []
    assert get(client, vault['id'], copy['id'], status=404)['error']['code'] == 'not_found'


def test_storage_statistics(client: TestClient, vault: dict) -> None:
    """
    Statistics count states, revisions and distinct stored bytes and name
    the largest files.
    """

    big = upload(client, vault['id'], 'shot.png', PNG)
    note = create(client, vault['id'], name='Plan.md', text='# Plan')
    old = create(client, vault['id'], name='old.txt', text='abc')

    write = client.put(f'{files_url(vault["id"])}/{old["id"]}/text', json={'text': 'abcd'})
    post(client, vault['id'], big['id'], '/duplicate', status=201)
    post(client, vault['id'], old['id'], '/archive')

    stats = client.get(f'{files_url(vault["id"])}/stats').json()

    assert write.status_code == 200
    assert stats['files'] == 4 and stats['archived'] == 1 and stats['archived_bytes'] == 4 and stats['note_backed'] == 1
    assert stats['revisions'] == 4 and stats['stored_bytes'] == len(PNG) + 3 + 4
    assert [item['name'] for item in stats['largest']][:2] == ['shot.png', 'shot copy.png']
    assert stats['limits']['max_note_bytes'] == 1_048_576 and note['note_id'] is not None


def test_starter_folders_are_offered_once(client: TestClient, vault: dict) -> None:
    """
    Starter folders are created only where missing, shared with notes.
    """

    folder(client, vault['id'], 'evidence')

    created = client.post(f'{files_url(vault["id"])}/starter-folders')
    again = client.post(f'{files_url(vault["id"])}/starter-folders')
    tree = client.get(f'/api/v1/vaults/{vault["id"]}/notes/folders').json()

    assert created.status_code == 201 and [item['name'] for item in created.json()] == ['Research', 'Payloads', 'Notes', 'Reports', 'Scripts', 'Documents', 'Attachments']
    assert again.json() == [] and len(tree) == 8


def test_deleting_a_folder_moves_its_files_up(client: TestClient, vault: dict) -> None:
    """
    Files of a deleted folder move to its parent; a name clash there
    stops the deletion.
    """

    outer = folder(client, vault['id'], 'outer')
    inner = folder(client, vault['id'], 'inner', outer['id'])
    file = create(client, vault['id'], name='x.txt', text='1', folder_id=inner['id'])
    clash = create(client, vault['id'], name='X.TXT', text='2', folder_id=outer['id'])

    refused = client.delete(f'/api/v1/vaults/{vault["id"]}/notes/folders/{inner["id"]}')

    assert refused.status_code == 409 and refused.json()['error']['details']['files'] == ['x.txt']

    patch(client, vault['id'], clash['id'], name='y.txt')

    assert client.delete(f'/api/v1/vaults/{vault["id"]}/notes/folders/{inner["id"]}').status_code == 204
    assert get(client, vault['id'], file['id'])['folder_id'] == outer['id']


def test_vault_deletion_removes_its_storage(client: TestClient, vault: dict) -> None:
    """
    Deleting a vault removes its storage directory.
    """

    upload(client, vault['id'], 'shot.png', PNG)

    directory = storage(client).vault_dir(vault['id'])

    assert directory.is_dir()
    assert client.delete(f'/api/v1/vaults/{vault["id"]}').status_code == 204

    for _ in range(50):
        if not directory.exists():
            break

        client.portal.call(_pause)

    assert not directory.exists()


def test_sweep_removes_incomplete_orphaned_and_dead_vault_contents(client: TestClient, vault: dict) -> None:
    """
    The start-up sweep keeps referenced contents only.
    """

    kept = upload(client, vault['id'], 'kept.txt', b'kept')
    layout = storage(client)
    orphan = layout.object_path(vault['id'], 'ab' * 32)
    dead = layout.object_path(vault['id'] + 50, 'cd' * 32)

    for path in (orphan, dead, layout.tmp / 'partial'):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'x')

    report = sweep(layout, {vault['id']}, {reference(vault['id'], kept['sha256'])})

    assert (report.tmp, report.vaults, report.objects) == (1, 1, 1)
    assert [path.name for path in objects(client, vault['id'])] == [kept['sha256']]
    assert not layout.vault_dir(vault['id'] + 50).exists()


async def _pause() -> None:
    """
    Let the event loop run briefly.
    """

    import asyncio

    await asyncio.sleep(0.02)
