"""
Withdrawn authorization stops testing: a linked program that closes,
stops being listed, or whose account is refused turns active testing off
in its vault with the reason (refusals then say why, and the user is
notified), only once; turning it back on is the user's; and the
suspension stops the vault's queued and running scans.
"""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import Scan, ScanStatus, Target
from app.models.scan import ScanType
from app.runtime.suspensions import stop_vault_work
from tests.bounty_fixtures import HackerOneFixture, program, scope


BASE = '/api/v1/bounty'


def linked(client: TestClient) -> tuple:
    server = HackerOneFixture(
        programs=[program('acme', 'Acme', identifier='1'), program('beta', 'Beta', identifier='2')],
        scopes={'acme': [scope('11', 'URL', 'https://api.acme.test')], 'beta': [scope('21', 'URL', 'https://beta.test')]},
    )
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'label': 'Main', 'username': 'alice', 'token': 'tok-123'}).json()

    client.post(f'{BASE}/accounts/{account["id"]}/sync')

    ids = {item['handle']: item['id'] for item in client.get(f'{BASE}/directory').json()['items']}
    vaults = {}

    for handle, program_id in ids.items():
        client.post(f'{BASE}/programs/{program_id}/refresh')
        vaults[handle] = client.post(f'{BASE}/programs/{program_id}/vault', json={'confirm': True}).json()['vault_id']

    return server, account, vaults


def engagement(client: TestClient, vault_id: int) -> dict:
    return client.get(f'/api/v1/vaults/{vault_id}/engagement').json()


def test_a_closed_or_unlisted_program_turns_testing_off(client: TestClient) -> None:
    server, account, vaults = linked(client)

    assert engagement(client, vaults['acme'])['active_testing'] is True

    server.programs[0]['attributes']['submission_state'] = 'disabled'
    server.programs = server.programs[:1]
    client.post(f'{BASE}/accounts/{account["id"]}/sync')

    acme = engagement(client, vaults['acme'])
    beta = engagement(client, vaults['beta'])

    assert acme['active_testing'] is False and 'closed to submissions' in acme['paused_reason']
    assert acme['refused_now']['code'] == 'active_testing_off' and 'closed to submissions' in acme['refused_now']['message']
    assert beta['active_testing'] is False and 'no longer listed' in beta['paused_reason']

    listed = client.get('/api/v1/notifications').json()
    notices = [item for item in (listed['items'] if isinstance(listed, dict) else listed) if item['kind'] == 'testing_suspended']

    assert len(notices) == 2

    version = acme['policy_version']
    client.post(f'{BASE}/accounts/{account["id"]}/sync')

    assert engagement(client, vaults['acme'])['policy_version'] == version

    restored = client.put(f'/api/v1/vaults/{vaults["acme"]}/engagement', json={'active_testing': True}).json()

    assert restored['active_testing'] is True and restored['paused_reason'] is None and restored['refused_now'] is None


def test_a_refused_account_suspends_its_vaults(client: TestClient) -> None:
    server, account, vaults = linked(client)

    server.refuse = 401
    assert client.post(f'{BASE}/accounts/{account["id"]}/sync').status_code == 422

    for vault_id in vaults.values():
        state = engagement(client, vault_id)

        assert state['active_testing'] is False and 'was refused' in state['paused_reason']


def test_suspension_cancels_the_vaults_active_scans(client: TestClient) -> None:
    _server, _account, vaults = linked(client)
    container = client.app.state.container
    target = client.post(f'/api/v1/vaults/{vaults["acme"]}/targets', json={'identifier': 'api.acme.test'}).json()

    async def queue() -> int:
        async with container.session_factory() as session:
            row = Scan(target_id=target['id'], scan_type=ScanType.WEB_CRAWL, status=ScanStatus.QUEUED)
            session.add(row)
            await session.commit()

            return row.id

    scan_id = client.portal.call(queue)
    cancelled = []

    class Runner:
        async def cancel(self, ident: int) -> bool:
            cancelled.append(ident)

            return True

    class Stand:
        session_factory = container.session_factory
        bus = container.bus
        intruder = container.intruder
        runner = Runner()

    stopped = client.portal.call(stop_vault_work, Stand(), vaults['acme'])

    assert cancelled == [scan_id] and stopped == {'scans': 1, 'attacks': 0}

    async def other_vault_scans() -> list:
        async with container.session_factory() as session:
            return (await session.execute(select(Scan.id).join(Target, Target.id == Scan.target_id).where(Target.vault_id == vaults['beta']))).scalars().all()

    assert client.portal.call(other_vault_scans) == []
