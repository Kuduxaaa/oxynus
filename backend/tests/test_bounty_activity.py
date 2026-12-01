"""
A synced report's activity is read on demand from its platform and not
stored: Bugcrowd's `include=activities` and HackerOne's activities on the
report, oldest first, with the platform's own kinds; a report Phantom
does not know is 404.
"""

import httpx

from fastapi.testclient import TestClient

from tests.bounty_fixtures import HackerOneFixture, program, report
from tests.bugcrowd_fixtures import BugcrowdFixture, engagement, submission


BASE = '/api/v1/bounty'


class Bugcrowd(BugcrowdFixture):
    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == '/v1/submissions/s1':
            assert request.url.params.get('include') == 'activities'

            return httpx.Response(200, json={
                'data': {'id': 's1', 'type': 'submission', 'attributes': {'state': 'triaged', 'severity': 'p2_high'}},
                'included': [
                    {'id': 'a2', 'type': 'activity', 'attributes': {'created_at': '2026-11-02T10:00:00Z', 'key': 'state_changed', 'state': 'triaged'}},
                    {'id': 'a1', 'type': 'activity', 'attributes': {'created_at': '2026-11-01T10:00:00Z', 'key': 'submitted'}},
                    {'id': 'x', 'type': 'engagement', 'attributes': {'name': 'Acme'}},
                ],
            })

        return super().handle(request)


class HackerOne(HackerOneFixture):
    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == '/v1/hackers/reports/r1':
            return httpx.Response(200, json={'data': {'id': 'r1', 'type': 'report', 'attributes': {'state': 'triaged'}, 'relationships': {'activities': {'data': [
                {'id': '9', 'type': 'activity-bug-triaged', 'attributes': {'message': 'Thanks, confirmed.', 'created_at': '2026-11-03T09:00:00Z'}},
            ]}}}})

        return super().handle(request)


def test_bugcrowd_submission_activity(client: TestClient) -> None:
    server = Bugcrowd([engagement('e1', 'Acme', 'acme')], {'e1': []}, submissions=[submission('s1', 'e1', 'IDOR', state='triaged')])
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'provider': 'bugcrowd', 'label': 'BC', 'username': 'id', 'token': 'secret'}).json()

    client.post(f'{BASE}/accounts/{account["id"]}/reports/sync')
    report_id = client.get(f'{BASE}/reports').json()[0]['id']
    activity = client.get(f'{BASE}/reports/{report_id}/activity').json()

    assert activity['state'] == 'triaged' and activity['severity'] == 'p2_high'
    assert [(item['kind'], item['detail']) for item in activity['activities']] == [('activity', 'submitted'), ('activity', 'triaged')]
    assert client.get(f'{BASE}/reports/999999/activity').status_code == 404


def test_hackerone_report_activity(client: TestClient) -> None:
    server = HackerOne(programs=[program('acme', 'Acme')], scopes={}, reports=[report('r1', 'IDOR', 'triaged')])
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'label': 'Main', 'username': 'alice', 'token': 'tok'}).json()

    client.post(f'{BASE}/accounts/{account["id"]}/reports/sync')
    report_id = client.get(f'{BASE}/reports').json()[0]['id']
    activity = client.get(f'{BASE}/reports/{report_id}/activity').json()

    assert activity['activities'] == [{'at': '2026-11-03T09:00:00Z', 'kind': 'activity-bug-triaged', 'detail': 'Thanks, confirmed.'}]
