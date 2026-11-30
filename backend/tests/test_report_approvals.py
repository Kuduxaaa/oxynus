"""
The approval history of a report: every move through review is kept
with who made it, whether finalising was forced, and the reviewer's
note, oldest first; staying in the same status adds nothing.
"""

from fastapi.testclient import TestClient

from tests.annotations_support import vault_url
from tests.reports_support import create_report


def move(client: TestClient, vault_id: int, report_id: int, **body) -> dict:
    response = client.post(f'{vault_url(vault_id)}/reports/{report_id}/status', json=body)

    assert response.status_code == 200, response.text

    return response.json()


def test_moves_through_review_are_kept(client: TestClient, vault: dict) -> None:
    report = create_report(client, vault['id'], title='Quarterly')

    move(client, vault['id'], report['id'], status='in_review', note='Ready for a second pair of eyes')
    move(client, vault['id'], report['id'], status='in_review')
    move(client, vault['id'], report['id'], status='final', force=True, note='Shipping with the known gaps')
    move(client, vault['id'], report['id'], status='draft', note='Client asked for a change')

    history = client.get(f'{vault_url(vault["id"])}/reports/{report["id"]}/history').json()

    assert [(item['from_status'], item['to_status']) for item in history] == [('draft', 'in_review'), ('in_review', 'final'), ('final', 'draft')]
    assert [item['forced'] for item in history] == [False, True, False]
    assert history[0]['note'] == 'Ready for a second pair of eyes' and history[0]['actor'] == 'user'
