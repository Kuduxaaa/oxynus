"""
Files attached to findings and reports: pinned revisions that retention
keeps, re-pinning, evidence that outlives a purged file, vault isolation
and removal with the object.
"""

from pathlib import Path
from typing import Any, Dict, List

from fastapi.testclient import TestClient

from tests.annotations_support import finding, target
from tests.files_support import create, files_url, get, limited_client, sha, write
from tests.reports_support import create_report, move


def attachments_url(vault_id: int) -> str:
    """
    The attachments collection of a vault.
    """

    return f'/api/v1/vaults/{vault_id}/attachments'


def attach(client: TestClient, vault_id: int, file_id: int, kind: str, object_id: int, status: int = 201, **fields: Any) -> Dict[str, Any]:
    """
    Attach a file, expecting a status.
    """

    response = client.post(attachments_url(vault_id), json={'file_id': file_id, 'kind': kind, 'object_id': object_id, **fields})

    assert response.status_code == status, response.text

    return response.json()


def listed(client: TestClient, vault_id: int, kind: str, object_id: int) -> List[Dict[str, Any]]:
    """
    The attachments of one object.
    """

    response = client.get(attachments_url(vault_id), params={'kind': kind, 'object_id': object_id})

    assert response.status_code == 200, response.text

    return response.json()


def test_attach_pins_the_current_revision(client: TestClient, vault: dict) -> None:
    """
    An attachment pins the file as it was; later edits show as changed,
    and attaching again re-pins.
    """

    issue = finding(client, vault['id'], target(client, vault['id'], '127.0.0.1')['id'])
    file = create(client, vault['id'], name='response.txt', text='token=abc')
    made = attach(client, vault['id'], file['id'], 'finding', issue['id'], note='the leaked token')

    assert made['revision'] == 1 and made['sha256'] == sha(b'token=abc') and made['note'] == 'the leaked token'
    assert made['object_label'] == issue['title'] and made['file_exists'] is True and made['changed'] is False

    write(client, vault['id'], file['id'], 'token=xyz')

    after = listed(client, vault['id'], 'finding', issue['id'])

    assert len(after) == 1 and after[0]['revision'] == 1 and after[0]['changed'] is True

    again = attach(client, vault['id'], file['id'], 'finding', issue['id'], status=200)

    assert again['id'] == made['id'] and again['revision'] == 2 and again['changed'] is False
    assert again['note'] == 'the leaked token'

    where = get(client, vault['id'], file['id'], '/attachments')

    assert [(item['kind'], item['object_id']) for item in where] == [('finding', issue['id'])]


def test_note_and_repin(client: TestClient, vault: dict) -> None:
    """
    PATCH changes the note or re-pins; DELETE detaches and keeps the file.
    """

    report = create_report(client, vault['id'], title='Engagement')
    file = create(client, vault['id'], name='scope.txt', text='a')
    made = attach(client, vault['id'], file['id'], 'report', report['id'])

    write(client, vault['id'], file['id'], 'b')

    url = f'{attachments_url(vault["id"])}/{made["id"]}'
    noted = client.patch(url, json={'note': 'scope as agreed'}).json()

    assert noted['note'] == 'scope as agreed' and noted['revision'] == 1

    repinned = client.patch(url, json={'repin': True}).json()

    assert repinned['revision'] == 2 and repinned['note'] == 'scope as agreed'
    assert client.delete(url).status_code == 204
    assert listed(client, vault['id'], 'report', report['id']) == []
    assert get(client, vault['id'], file['id'])['name'] == 'scope.txt'


def test_evidence_outlives_a_purged_file(client: TestClient, vault: dict) -> None:
    """
    Purging an attached file keeps the attachment with what it was.
    """

    issue = finding(client, vault['id'], target(client, vault['id'], '127.0.0.1')['id'])
    file = create(client, vault['id'], name='dump.txt', text='secret')

    attach(client, vault['id'], file['id'], 'finding', issue['id'])

    assert client.delete(f'{files_url(vault["id"])}/{file["id"]}').status_code == 200
    assert client.post(f'{files_url(vault["id"])}/{file["id"]}/purge').status_code == 204

    kept = listed(client, vault['id'], 'finding', issue['id'])

    assert len(kept) == 1 and kept[0]['file_id'] is None and kept[0]['file_exists'] is False
    assert kept[0]['name'] == 'dump.txt' and kept[0]['sha256'] == sha(b'secret')

    repin = client.patch(f'{attachments_url(vault["id"])}/{kept[0]["id"]}', json={'repin': True})

    assert repin.status_code == 409 or repin.status_code == 400, repin.text


def test_trashed_files_and_other_vaults_are_refused(client: TestClient, vault: dict) -> None:
    """
    A trashed file cannot be attached; a file or object of another vault
    reads as not found.
    """

    other = client.post('/api/v1/vaults', json={'name': 'Other', 'target_domain': '127.0.0.1'}).json()
    issue = finding(client, vault['id'], target(client, vault['id'], '127.0.0.1')['id'])
    foreign_issue = finding(client, other['id'], target(client, other['id'], '127.0.0.1')['id'])
    file = create(client, vault['id'], name='a.txt', text='a')
    foreign_file = create(client, other['id'], name='b.txt', text='b')

    attach(client, vault['id'], foreign_file['id'], 'finding', issue['id'], status=404)
    attach(client, vault['id'], file['id'], 'finding', foreign_issue['id'], status=404)

    assert client.get(attachments_url(vault['id']), params={'kind': 'finding', 'object_id': foreign_issue['id']}).status_code == 404

    assert client.delete(f'{files_url(vault["id"])}/{file["id"]}').status_code == 200
    assert client.post(attachments_url(vault['id']), json={'file_id': file['id'], 'kind': 'finding', 'object_id': issue['id']}).status_code in (400, 409)


def test_attachments_go_with_their_object(client: TestClient, vault: dict) -> None:
    """
    Deleting a finding, a report or a finding's target removes its
    attachments and keeps the files.
    """

    host = target(client, vault['id'], '127.0.0.1')
    first = finding(client, vault['id'], host['id'], title='One')
    second = finding(client, vault['id'], host['id'], title='Two')
    report = create_report(client, vault['id'], title='R')
    file = create(client, vault['id'], name='e.txt', text='e')

    attach(client, vault['id'], file['id'], 'finding', first['id'])
    attach(client, vault['id'], file['id'], 'finding', second['id'])
    attach(client, vault['id'], file['id'], 'report', report['id'])

    assert client.delete(f'/api/v1/vaults/{vault["id"]}/findings/{first["id"]}').status_code == 204
    assert client.delete(f'/api/v1/vaults/{vault["id"]}/reports/{report["id"]}').status_code == 204
    assert len(get(client, vault['id'], file['id'], '/attachments')) == 1
    assert client.delete(f'/api/v1/vaults/{vault["id"]}/targets/{host["id"]}').status_code == 204
    assert get(client, vault['id'], file['id'], '/attachments') == []


def test_retention_keeps_pinned_revisions(tmp_path: Path) -> None:
    """
    A pinned revision survives retention and does not count toward it.
    """

    with limited_client(tmp_path, FILES_REVISIONS_KEPT=2) as client:
        vault_id = client.post('/api/v1/vaults', json={'name': 'Pins', 'target_domain': '127.0.0.1'}).json()['id']
        issue = finding(client, vault_id, target(client, vault_id, '127.0.0.1')['id'])
        file = create(client, vault_id, name='log.txt', text='v1')

        attach(client, vault_id, file['id'], 'finding', issue['id'])

        for text in ('v2', 'v3', 'v4'):
            write(client, vault_id, file['id'], text)

        numbers = [item['number'] for item in get(client, vault_id, file['id'], '/revisions')]

        assert numbers == [4, 3, 1]
        assert client.get(f'{files_url(vault_id)}/{file["id"]}/revisions/1/content').content == b'v1'


def test_a_final_report_keeps_its_files(client: TestClient, vault: dict) -> None:
    """
    A final (locked) report's files change only once it is reopened.
    """

    report = create_report(client, vault['id'], title='Locked')
    first = create(client, vault['id'], name='one.txt', text='1')
    second = create(client, vault['id'], name='two.txt', text='2')
    made = attach(client, vault['id'], first['id'], 'report', report['id'])

    move(client, vault['id'], report['id'], 'in_review')
    move(client, vault['id'], report['id'], 'final', force=True)

    assert client.post(attachments_url(vault['id']), json={'file_id': second['id'], 'kind': 'report', 'object_id': report['id']}).status_code == 409
    assert client.delete(f'{attachments_url(vault["id"])}/{made["id"]}').status_code == 409
    assert len(listed(client, vault['id'], 'report', report['id'])) == 1


def test_rendered_reports_list_evidence_files(client: TestClient, vault: dict) -> None:
    """
    A finding section lists its evidence files as pinned (name, revision,
    SHA-256, note), not as the file is now, and they count as evidence.
    """

    issue = finding(client, vault['id'], target(client, vault['id'], '127.0.0.1')['id'], title='Token leak')
    file = create(client, vault['id'], name='response.txt', text='token=abc')

    attach(client, vault['id'], file['id'], 'finding', issue['id'], note='the leaked token')
    write(client, vault['id'], file['id'], 'token=xyz')

    report = create_report(client, vault['id'], template='pentest', finding_ids=[issue['id']])
    url = f'/api/v1/vaults/{vault["id"]}/reports/{report["id"]}'
    content = client.get(f'{url}/render').json()['content']

    assert '#### Evidence files' in content
    assert f'`response.txt` (revision 1, 9 B), SHA-256 `{sha(b"token=abc")}` — the leaked token' in content

    issues = client.get(f'{url}/validate').json()

    assert 'no_evidence' not in {item['code'] for item in issues.get('warnings', [])}


def test_snapshots_keep_evidence_files() -> None:
    """
    A stored document reads its evidence files back, and an older one
    without them still reads.
    """

    from app.core.reports.document import DocSection, FileEvidenceData, ReportDocument, document_from

    item = FileEvidenceData(name='dump.bin', sha256='a' * 64, size=2048, revision=3, exists=False)
    stored = ReportDocument(title='R', template='pentest', status='draft', sections=[DocSection(1, 'finding', 'F', files=[item])]).to_dict()

    assert document_from(stored).sections[0].files == [item]

    del stored['sections'][0]['files']

    assert document_from(stored).sections[0].files == []
