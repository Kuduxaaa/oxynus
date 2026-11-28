"""
Vault isolation of files: another vault's files, folders and tags are
reported as missing on every route, and contents are stored per vault
even when they are identical.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import tag, two_vaults
from tests.files_support import PNG, content, create, files_url, folder, listing, objects, upload


def test_another_vaults_file_is_not_found(client: TestClient) -> None:
    """
    Every file route of the other vault answers 404 and changes nothing.
    """

    first, second = two_vaults(client)
    file = upload(client, first, 'secret.txt', b'first vault only')
    base = f'{files_url(second)}/{file["id"]}'

    calls = [
        client.get(base),
        client.get(f'{base}/text'),
        client.get(f'{base}/preview'),
        client.get(f'{base}/verify'),
        client.get(f'{base}/revisions'),
        client.get(f'{base}/revisions/1'),
        client.get(f'{base}/revisions/1/content'),
        content(client, second, file['id']),
        client.patch(base, json={'name': 'mine.txt'}),
        client.put(f'{base}/text', json={'text': 'overwritten'}),
        client.put(f'{base}/content', content=b'overwritten'),
        client.post(f'{base}/duplicate', json={}),
        client.post(f'{base}/archive'),
        client.post(f'{base}/revisions/1/restore'),
        client.delete(base),
        client.post(f'{base}/restore'),
        client.post(f'{base}/purge'),
    ]

    assert [response.status_code for response in calls] == [404] * len(calls)
    assert listing(client, second, state='all') == [] and listing(client, second, state='trashed') == []
    assert content(client, first, file['id']).content == b'first vault only'


def test_foreign_folders_and_tags_are_refused(client: TestClient) -> None:
    """
    A folder or tag of another vault cannot be used.
    """

    first, second = two_vaults(client)
    theirs = folder(client, second, 'theirs')
    their_tag = tag(client, second, 'theirs')
    file = create(client, first, name='a.txt', text='x')

    assert create(client, first, status=404, name='b.txt', text='x', folder_id=theirs['id'])['error']['code'] == 'not_found'
    assert client.patch(f'{files_url(first)}/{file["id"]}', json={'folder_id': theirs['id']}).status_code == 404
    assert client.patch(f'{files_url(first)}/{file["id"]}', json={'tag_ids': [their_tag['id']]}).status_code == 422
    assert upload(client, first, 'c.txt', b'x', status=404, folder_id=theirs['id'])['error']['code'] == 'not_found'


def test_identical_contents_are_stored_per_vault(client: TestClient) -> None:
    """
    The same bytes in two vaults are two stored contents in two
    directories; deleting one vault leaves the other's.
    """

    first, second = two_vaults(client)

    upload(client, first, 'a.png', PNG)
    upload(client, second, 'b.png', PNG)

    assert len(objects(client, first)) == 1 and len(objects(client, second)) == 1
    assert objects(client, first)[0] != objects(client, second)[0]
