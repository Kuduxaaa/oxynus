"""
Report isolation tests: a report, section, comment or snapshot of
another vault answers exactly like one that does not exist, and a report
cannot reach another vault's findings, requests or notes.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import seed_flows, target, two_vaults
from tests.notes_support import create as create_note
from tests.reports_support import call, create_report, finding, report_url, reports_url


def test_other_vaults_reports_are_not_found(client: TestClient) -> None:
    """
    Every route of a report of vault A answers 404 through vault B.
    """

    first, second = two_vaults(client)
    report = create_report(client, first)
    section = report['sections'][0]
    comment = call(client, 'POST', f'{report_url(first, report["id"])}/comments', expect=201, body='mine')
    snapshot = call(client, 'POST', f'{report_url(first, report["id"])}/snapshots', expect=201)
    url = report_url(second, report['id'])

    responses = [
        client.get(url),
        client.patch(url, json={'title': 'x'}),
        client.post(f'{url}/status', json={'status': 'in_review'}),
        client.post(f'{url}/sections', json={'kind': 'custom'}),
        client.patch(f'{url}/sections/{section["id"]}', json={'body': 'x'}),
        client.put(f'{url}/sections/order', json={'section_ids': [section['id']]}),
        client.post(f'{url}/sections/{section["id"]}/refresh'),
        client.get(f'{url}/comments'),
        client.patch(f'{url}/comments/{comment["id"]}', json={'resolved': True}),
        client.get(f'{url}/validate'),
        client.get(f'{url}/render'),
        client.get(f'{url}/export'),
        client.get(f'{url}/snapshots'),
        client.get(f'{url}/snapshots/{snapshot["id"]}'),
        client.get(f'{url}/snapshots/{snapshot["id"]}/export'),
        client.delete(url),
    ]

    assert [response.status_code for response in responses] == [404] * len(responses)
    assert call(client, 'GET', reports_url(second)) == [] and len(call(client, 'GET', reports_url(first))) == 1
    assert client.get(f'{reports_url(9999)}').status_code == 404


def test_reports_cannot_reach_another_vaults_objects(client: TestClient) -> None:
    """
    Findings, requests and notes of vault B are refused when building or
    editing a report of vault A, and a section of another report is not
    found.
    """

    first, second = two_vaults(client)
    theirs = finding(client, second, target(client, second, 'b.test')['id'], title='Theirs')
    flow = seed_flows(client, second, [{'host': 'b.test'}])[0]
    note = create_note(client, second, title='Their note')

    mine = create_report(client, first)
    other = create_report(client, first)
    url = report_url(first, mine['id'])

    assert create_report(client, first, status=422, finding_ids=[theirs['id']])['error']['details']['finding_ids'] == [theirs['id']]
    assert create_report(client, first, status=422, note_ids=[note['id']])['error']['details']['note_ids'] == [note['id']]
    assert call(client, 'POST', f'{url}/sections', expect=422, kind='finding', finding_id=theirs['id'])
    assert call(client, 'POST', f'{url}/sections', expect=422, kind='custom', evidence_flow_ids=[flow])
    assert call(client, 'PATCH', f'{url}/sections/{mine["sections"][0]["id"]}', expect=422, note_id=note['id'])
    assert call(client, 'PATCH', f'{url}/sections/{other["sections"][0]["id"]}', expect=404, body='x')['error']['code'] == 'not_found'
