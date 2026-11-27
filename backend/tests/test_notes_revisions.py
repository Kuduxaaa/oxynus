"""
Note revision tests: autosave coalescing, new revisions after the
window or another writer, restore, pruning and ownership.
"""

import pytest

from fastapi.testclient import TestClient

from tests.notes_support import age_revisions, create, notes_url, patch, read, revisions
from tests.test_mcp import tool


def test_rapid_saves_share_one_revision(client: TestClient, vault: dict) -> None:
    """
    Saves by the same writer within the window update the newest
    revision; it always equals the note.
    """

    note = create(client, vault['id'], title='Draft', body='a')

    for body in ('ab', 'abc', 'abcd'):
        patch(client, vault['id'], note['id'], body=body)

    listed = revisions(client, vault['id'], note['id'])
    detail = client.get(f'{notes_url(vault["id"])}/{note["id"]}/revisions/{listed[0]["id"]}').json()

    assert len(listed) == 1 and listed[0]['size'] == 4 and detail['body'] == 'abcd'
    assert listed[0]['updated_at'] >= listed[0]['created_at']


def test_new_revision_after_the_window_and_none_without_change(client: TestClient, vault: dict) -> None:
    """
    A save after the window starts a revision; a save that changes
    neither title nor body records nothing.
    """

    note = create(client, vault['id'], title='Draft', body='one')

    age_revisions(client, note['id'])
    patch(client, vault['id'], note['id'], body='two')
    age_revisions(client, note['id'])
    patch(client, vault['id'], note['id'], body='two', pinned=True)

    listed = revisions(client, vault['id'], note['id'])

    assert [item['size'] for item in listed] == [3, 3]
    assert read(client, vault['id'], note['id'])['revision_count'] == 2


def test_another_writer_starts_a_revision(client: TestClient, vault: dict) -> None:
    """
    An agent's save right after the user's is kept apart, with its actor.
    """

    note = create(client, vault['id'], title='Shared', body='user text')

    tool(client, 'note_update', vault_id=vault['id'], note_id=note['id'], append='agent text')

    listed = revisions(client, vault['id'], note['id'])

    assert [item['actor'] for item in listed] == ['agent', 'user']


def test_restore_brings_content_back_as_a_new_revision(client: TestClient, vault: dict) -> None:
    """
    Restoring an old revision sets title and body and records the restore
    as the newest revision, even inside the window.
    """

    note = create(client, vault['id'], title='First title', body='see [[flow:5]]')

    age_revisions(client, note['id'])
    patch(client, vault['id'], note['id'], title='Second title', body='rewritten')

    oldest = revisions(client, vault['id'], note['id'])[-1]
    restored = client.post(f'{notes_url(vault["id"])}/{note["id"]}/revisions/{oldest["id"]}/restore').json()
    listed = revisions(client, vault['id'], note['id'])

    assert restored['title'] == 'First title' and restored['body'] == 'see [[flow:5]]'
    assert [link['id'] for link in restored['links']] == [5]
    assert len(listed) == 3 and listed[0]['title'] == 'First title'


def test_oldest_revisions_are_pruned(client: TestClient, vault: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Past the revision bound the oldest revisions go; the newest stays.
    """

    monkeypatch.setattr('app.services.notes.content.MAX_REVISIONS_PER_NOTE', 3)

    note = create(client, vault['id'], body='v0')

    for index in range(1, 6):
        age_revisions(client, note['id'])
        patch(client, vault['id'], note['id'], body=f'v{index}')

    listed = revisions(client, vault['id'], note['id'])
    newest = client.get(f'{notes_url(vault["id"])}/{note["id"]}/revisions/{listed[0]["id"]}').json()

    assert len(listed) == 3 and newest['body'] == 'v5'


def test_revisions_belong_to_their_note(client: TestClient, vault: dict) -> None:
    """
    A revision id of another note is not found under this one.
    """

    first = create(client, vault['id'], body='a')
    second = create(client, vault['id'], body='b')
    other = revisions(client, vault['id'], second['id'])[0]

    response = client.get(f'{notes_url(vault["id"])}/{first["id"]}/revisions/{other["id"]}')
    restore = client.post(f'{notes_url(vault["id"])}/{first["id"]}/revisions/{other["id"]}/restore')

    assert response.status_code == 404 and restore.status_code == 404
    assert read(client, vault['id'], first['id'])['body'] == 'a'
