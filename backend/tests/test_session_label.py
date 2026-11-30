"""
Session labels: flows captured while a label is set carry it, `label:`
in the history search finds them (case-insensitive, `label:none` for the
unlabelled), the status reports the label, blank clears it, and invalid
labels are refused.
"""

from fastapi.testclient import TestClient

from app.config import Settings
from tests.annotations_support import vault_url
from tests.capture_support import API, sized_server, start_proxy, stored_flows, through_proxy
from tests.test_proxy_intercept import wait_until


def label(client: TestClient, value) -> dict:
    response = client.put(f'{API}/proxy/session-label', json={'label': value})

    assert response.status_code == 200, response.text

    return response.json()


def search(client: TestClient, vault_id: int, text: str) -> list:
    return [row['session_label'] for row in client.get(f'{vault_url(vault_id)}/flows', params={'search': text}).json()]


def test_captured_flows_carry_the_label_in_effect(client: TestClient, vault: dict, settings: Settings) -> None:
    with sized_server() as base:
        start_proxy(client, vault['id'])

        through_proxy(settings, f'{base}/plain')
        wait_until(lambda: len(stored_flows(client, vault['id'])) == 1)

        assert label(client, '  Admin  ')['session_label'] == 'Admin'
        through_proxy(settings, f'{base}/as-admin')
        wait_until(lambda: len(stored_flows(client, vault['id'])) == 2)

        assert label(client, '')['session_label'] is None
        through_proxy(settings, f'{base}/plain-again')
        wait_until(lambda: len(stored_flows(client, vault['id'])) == 3)

    assert [flow.session_label for flow in stored_flows(client, vault['id'])] == [None, 'Admin', None]
    assert search(client, vault['id'], 'label:admin') == ['Admin']
    assert search(client, vault['id'], 'label:none') == [None, None]
    assert client.get(f'{API}/proxy/status').json()['session_label'] is None


def test_invalid_labels_are_refused(client: TestClient) -> None:
    assert client.put(f'{API}/proxy/session-label', json={'label': 'x' * 65}).status_code == 422
    assert client.put(f'{API}/proxy/session-label', json={'label': 'bad\nlabel'}).status_code == 422
    assert label(client, None)['session_label'] is None
