"""
HackerOne program extras: the weakness types a program lists and the
report categories it excludes from rewards are read on every scope
refresh and kept on the program (a platform that lacks them leaves the
refresh intact); disclosed Hacktivity and the researcher's earnings are
read on demand, only disclosed items kept, and refused for platforms
that do not offer them.
"""

from fastapi.testclient import TestClient

from tests.bounty_fixtures import HackerOneFixture, program, scope
from tests.bugcrowd_fixtures import BugcrowdFixture, engagement


BASE = '/api/v1/bounty'


def test_weaknesses_exclusions_hacktivity_and_earnings(client: TestClient) -> None:
    server = HackerOneFixture(programs=[program('acme', 'Acme', identifier='1')], scopes={'acme': [scope('11', 'URL', 'https://api.acme.test')]})
    server.weaknesses['acme'] = [
        {'id': '1', 'type': 'weakness', 'attributes': {'name': 'Cross-Site Request Forgery (CSRF)', 'external_id': 'cwe-352'}},
        {'id': '2', 'type': 'weakness', 'attributes': {'name': 'Information Disclosure', 'external_id': None}},
    ]
    server.exclusions['acme'] = [{'id': '9', 'type': 'scope-exclusion', 'attributes': {'category': 'Clickjacking', 'details': 'On pages without sensitive actions'}}]
    server.hacktivity = [
        {'id': 'h1', 'type': 'report', 'attributes': {'title': 'Stored XSS', 'disclosed': True, 'severity_rating': 'high', 'total_awarded_amount': 2500, 'url': 'https://hackerone.com/reports/1'}},
        {'id': 'h2', 'type': 'report', 'attributes': {'title': 'Hidden', 'disclosed': False}},
    ]
    server.balance = 105
    server.earned = [{'id': 'e1', 'type': 'earning-bounty-earned', 'attributes': {'amount': 500, 'created_at': '2026-10-01T00:00:00Z'}, 'relationships': {'team': {'data': {'attributes': {'handle': 'acme'}}}}}]
    server.payouts = [{'amount': 400, 'paid_out_at': '2026-10-05T00:00:00Z', 'status': 'sent'}]
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'label': 'Main', 'username': 'alice', 'token': 'tok'}).json()

    client.post(f'{BASE}/accounts/{account["id"]}/sync')
    acme = client.get(f'{BASE}/directory').json()['items'][0]['id']

    assert client.post(f'{BASE}/programs/{acme}/refresh').status_code == 200

    detail = client.get(f'{BASE}/programs/{acme}').json()

    assert detail['weaknesses'] == [{'name': 'Cross-Site Request Forgery (CSRF)', 'cwe': 'CWE-352'}, {'name': 'Information Disclosure', 'cwe': None}]
    assert detail['exclusions'] == [{'category': 'Clickjacking', 'details': 'On pages without sensitive actions'}]

    disclosed = client.get(f'{BASE}/programs/{acme}/hacktivity').json()

    assert [item['title'] for item in disclosed] == ['Stored XSS'] and disclosed[0]['awarded'] == 2500

    money = client.get(f'{BASE}/accounts/{account["id"]}/earnings').json()

    assert money['balance'] == 105 and money['earnings'] == [{'kind': 'earning-bounty-earned', 'amount': 500, 'at': '2026-10-01T00:00:00Z', 'program': 'acme'}]
    assert money['payouts'] == [{'amount': 400, 'at': '2026-10-05T00:00:00Z', 'status': 'sent'}]

    server.weaknesses.clear()
    server.exclusions.clear()
    assert client.post(f'{BASE}/programs/{acme}/refresh').status_code == 200
    assert client.get(f'{BASE}/programs/{acme}').json()['weaknesses'][0]['cwe'] == 'CWE-352'


def test_other_platforms_do_not_offer_them(client: TestClient) -> None:
    server = BugcrowdFixture([engagement('e1', 'Acme', 'acme')], {'e1': []})
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'provider': 'bugcrowd', 'label': 'BC', 'username': 'id', 'token': 'secret'}).json()

    client.post(f'{BASE}/accounts/{account["id"]}/sync')
    acme = client.get(f'{BASE}/directory').json()['items'][0]['id']

    assert client.get(f'{BASE}/programs/{acme}/hacktivity').status_code == 409
    assert client.get(f'{BASE}/accounts/{account["id"]}/earnings').status_code == 409
