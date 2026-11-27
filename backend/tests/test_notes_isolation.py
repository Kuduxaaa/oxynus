"""
Note isolation tests: notes, folders, tags and references never cross
vaults, and deleting a vault deletes its notebook.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import tag, target, two_vaults
from tests.notes_support import create, folder, notes_url, patch, read, run_sql, titles


def test_other_vaults_see_nothing(client: TestClient) -> None:
    """
    A note or folder of another vault answers like one that does not
    exist; its tags are unknown; lists and backlinks stay in their vault.
    """

    first, second = two_vaults(client)
    secret = create(client, first, title='First only', body='[[flow:1]]')
    shelf = folder(client, first, 'shelf')
    label = tag(client, first, 'first-tag')
    url = f'{notes_url(second)}/{secret["id"]}'

    assert read(client, second, secret['id'], status=404)['error']['code'] == 'not_found'
    assert client.patch(url, json={'title': 'taken'}).status_code == 404
    assert client.delete(url).status_code == 404
    assert client.post(f'{url}/archive').status_code == 404
    assert client.get(f'{url}/revisions').status_code == 404
    assert client.get(f'{url}/export').status_code == 404
    assert create(client, second, status=404, folder_id=shelf['id'])['error']['code'] == 'not_found'
    assert create(client, second, status=422, tag_ids=[label['id']])['error']['details']['tag_ids'] == [label['id']]
    assert client.patch(f'{notes_url(second)}/folders/{shelf["id"]}', json={'name': 'x'}).status_code == 404
    assert titles(client, second) == [] and client.get(f'{notes_url(second)}/folders').json() == []
    assert client.get(f'{notes_url(second)}/backlinks', params={'kind': 'flow', 'id': 1}).json()['notes'] == []
    assert read(client, first, secret['id'])['title'] == 'First only'


def test_references_to_other_vaults_read_as_missing(client: TestClient) -> None:
    """
    A reference to an object or note of another vault resolves as
    missing, never revealing its label.
    """

    first, second = two_vaults(client)
    owner = target(client, first, 'a.test')
    hidden = create(client, first, title='Hidden title')
    note = create(client, second, body=f'[[target:{owner["id"]}]] [[note:{hidden["id"]}]]')

    assert [link['exists'] for link in note['links']] == [False, False]
    assert 'a.test' not in str(note) and 'Hidden title' not in str(note)
    assert read(client, first, hidden['id'])['backlinks'] == []


def test_deleting_a_vault_deletes_its_notebook(client: TestClient) -> None:
    """
    Notes, folders, revisions, references and tag links go with the vault.
    """

    first, second = two_vaults(client)
    auth = tag(client, first, 'auth')
    shelf = folder(client, first, 'shelf')
    note = create(client, first, body='[[flow:1]]', folder_id=shelf['id'], tag_ids=[auth['id']])
    kept = create(client, second, title='Kept')

    patch(client, first, note['id'], body='[[flow:2]]')

    assert client.delete(f'/api/v1/vaults/{first}').status_code == 204

    for table in ('research_notes', 'note_folders', 'note_revisions', 'note_links', 'note_tags'):
        rows = run_sql(client, f'SELECT COUNT(*) FROM {table}')[0][0]

        assert rows == (1 if table in ('research_notes', 'note_revisions') else 0), table

    assert read(client, second, kept['id'])['title'] == 'Kept'
