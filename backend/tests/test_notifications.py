"""
Notifications: a repeat within the hour folds into one notification
with a count, read ones are not folded into, marking read works, a
finished scan notifies about new findings and about a resolved finding
observed again, and agents cannot read notifications.
"""

from fastapi.testclient import TestClient

from app.models import Scan, ScanStatus, ScanType
from app.services.notifications import notify
from app.services.scan_notices import notice_scan
from tests.agent_support import issue_token
from tests.annotations_support import target, vault_url


def raise_notice(client: TestClient, vault_id: int, key: str) -> int:
    container = client.app.state.container

    async def run() -> int:
        async with container.session_factory() as session:
            return await notify(session, container.bus, vault_id, 'new_assets', 'Assets', None, '/assets', key)

    return client.portal.call(run)


def test_repeats_fold_and_marking_read(client: TestClient, vault: dict) -> None:
    first = raise_notice(client, vault['id'], 'k1')

    assert raise_notice(client, vault['id'], 'k1') == first

    rows = client.get('/api/v1/notifications').json()

    assert (rows[0]['id'], rows[0]['count']) == (first, 2)
    assert client.get('/api/v1/notifications/unread-count').json()['unread'] == 1
    assert client.post('/api/v1/notifications/read', json={}).json()['marked'] == 1
    assert raise_notice(client, vault['id'], 'k1') != first
    assert len(client.get('/api/v1/notifications?unread=true').json()) == 1


def test_scan_notices_new_findings_and_regressions(client: TestClient, vault: dict) -> None:
    host = target(client, vault['id'], '127.0.0.1')
    finding = client.post(f'{vault_url(vault["id"])}/findings', json={'title': 'Reflected XSS', 'severity': 'high', 'target_id': host['id'], 'affected_url': 'http://127.0.0.1/q'}).json()

    client.patch(f'{vault_url(vault["id"])}/findings/{finding["id"]}', json={'status': 'resolved'})

    container = client.app.state.container

    async def run() -> None:
        async with container.session_factory() as session:
            scan = Scan(target_id=host['id'], scan_type=ScanType.VULNERABILITY_SCAN, status=ScanStatus.COMPLETED, config={})
            session.add(scan)
            await session.commit()
            await notice_scan(session, container.bus, vault['id'], scan, '127.0.0.1', [{'signature_pk': None, 'title': 'Reflected XSS', 'severity': 'high', 'url': 'http://127.0.0.1/q'}], 2)

    client.portal.call(run)

    kinds = {row['kind']: row for row in client.get('/api/v1/notifications').json()}

    assert kinds['new_findings']['title'] == '2 new findings on 127.0.0.1'
    assert kinds['regression']['link'] == f'/findings?finding={finding["id"]}'
    assert client.get(f'{vault_url(vault["id"])}/findings/{finding["id"]}').json()['status'] == 'resolved'


def test_agents_cannot_read_notifications(client: TestClient) -> None:
    token, _ = issue_token(client, preset='full_access')

    assert client.get('/api/v1/notifications', headers={'Authorization': f'Bearer {token}'}).status_code in (401, 403)
