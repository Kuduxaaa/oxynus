"""
Every read from a platform is recorded: a sync that ends ok with its
counts; values the platform sends that Phantom does not know (drift); a
sync whose later page fails ends partial and marks nothing unlisted; an
answer without the expected list is `api_changed`; scope refreshes and
report syncs are recorded too.
"""

import httpx

from fastapi.testclient import TestClient

from tests.bounty_fixtures import HackerOneFixture, program, scope


BASE = '/api/v1/bounty'


class Flaky(HackerOneFixture):
    """
    Fails the second page of programs while `broken` is set, or answers
    without a data list while `changed` is set.
    """

    broken = False
    changed = False

    def handle(self, request: httpx.Request) -> httpx.Response:
        if self.changed and request.url.path.endswith('/programs'):
            return httpx.Response(200, json={'programs': []})

        if self.broken and request.url.path.endswith('/programs') and request.url.params.get('page[number]') == '2':
            return httpx.Response(502, json={})

        return super().handle(request)


def runs(client: TestClient, account_id: int) -> list:
    return client.get(f'{BASE}/accounts/{account_id}/runs').json()


def test_reads_are_recorded_with_outcome_counts_and_drift(client: TestClient) -> None:
    server = Flaky(programs=[program('acme', 'Acme', identifier='1'), program('beta', 'Beta', identifier='2', state='paused_mode')], scopes={'acme': [scope('11', 'URL', 'https://api.acme.test')]}, page_size=1)
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'label': 'Main', 'username': 'alice', 'token': 'tok-123'}).json()

    client.post(f'{BASE}/accounts/{account["id"]}/sync')
    first = runs(client, account['id'])[0]

    assert first['kind'] == 'programs' and first['outcome'] == 'ok' and first['trigger'] == 'user'
    assert first['counts'] == {'added': 2, 'updated': 0, 'unlisted': 0}
    assert first['drift'] == ['state=paused_mode']

    server.broken = True
    assert client.post(f'{BASE}/accounts/{account["id"]}/sync').status_code == 200

    partial = runs(client, account['id'])[0]

    assert partial['outcome'] == 'partial' and partial['error_code'] == 'unavailable'
    assert partial['counts']['unlisted'] == 0
    assert all(item['listed'] for item in client.get(f'{BASE}/directory').json()['items'])

    server.broken = False
    server.changed = True
    failed = client.post(f'{BASE}/accounts/{account["id"]}/sync')

    assert failed.status_code == 422 and failed.json()['error']['details']['code'] == 'api_changed'
    assert runs(client, account['id'])[0]['outcome'] == 'failed' and runs(client, account['id'])[0]['error_code'] == 'api_changed'

    server.changed = False
    acme = next(item['id'] for item in client.get(f'{BASE}/directory').json()['items'] if item['handle'] == 'acme')
    client.post(f'{BASE}/programs/{acme}/refresh')
    client.post(f'{BASE}/accounts/{account["id"]}/reports/sync')

    kinds = [(item['kind'], item['outcome']) for item in runs(client, account['id'])[:2]]

    assert kinds == [('reports', 'ok'), ('scope', 'ok')]
    assert runs(client, account['id'])[1]['program_id'] == acme and runs(client, account['id'])[1]['counts'] == {'items': 1}
