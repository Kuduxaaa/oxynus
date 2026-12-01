"""
Private execution environments: a scan started in an environment waits
for its worker instead of running here; the worker (Phantom's own
engines) claims it with its token, scans the local lab within the
environment's networks, reports findings and log lines, leases requests
through the engagement gate and completes it; a user cancel reaches the
worker; tokens, vaults and networks are checked.
"""

import asyncio
import time

from typing import List

import httpx
import pytest

from fastapi.testclient import TestClient

from app.core.environments import allows, parse_networks
from scripts.scan_worker import work
from tests.agent_support import bearer, issue_token


API = '/api/v1/execution-environments'


def relay(client: TestClient, calls: List[str]) -> httpx.MockTransport:
    """
    Sends the worker's requests to the test app.
    """

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        answer = client.post(request.url.path, content=request.content, headers={'Authorization': request.headers['authorization'], 'Content-Type': 'application/json'})

        return httpx.Response(answer.status_code, content=answer.content, headers={'Content-Type': 'application/json'})

    return httpx.MockTransport(handle)


def environment(client: TestClient, vault: dict, networks=('127.0.0.0/8',)) -> dict:
    created = client.post(API, json={'name': 'Lab segment', 'vault_ids': [vault['id']], 'networks': list(networks)})

    assert created.status_code == 201, created.text

    return created.json()


def start(client: TestClient, vault: dict, url: str, environment_id: int) -> dict:
    target = client.post(f'/api/v1/vaults/{vault["id"]}/targets', json={'identifier': '127.0.0.1'}).json()
    created = client.post(f'/api/v1/vaults/{vault["id"]}/scans', json={'target_id': target['id'], 'url': url, 'config': {'signatures': {'tags': ['xss']}}, 'environment_id': environment_id})

    assert created.status_code == 202, created.text

    return created.json()


def scan_of(client: TestClient, vault: dict, scan_id: int) -> dict:
    return client.get(f'/api/v1/vaults/{vault["id"]}/scans/{scan_id}').json()


def test_a_worker_runs_the_scan_and_reports_back(client: TestClient, vault: dict, lab_server: str) -> None:
    made = environment(client, vault)
    token = made['token']

    assert token.startswith('phx_') and made['environment']['token_prefix'] == token[:10]

    scan = start(client, vault, f'{lab_server}/', made['environment']['id'])
    time.sleep(0.5)

    assert scan_of(client, vault, scan['id'])['status'] == 'queued'
    assert client.get(API).json()[0]['queued'] == 1

    calls: List[str] = []
    ran = asyncio.run(work('http://testserver', token, once=True, transport=relay(client, calls)))
    detail = scan_of(client, vault, scan['id'])
    findings = client.get(f'/api/v1/vaults/{vault["id"]}/findings').json()

    assert ran == 1 and detail['status'] == 'completed', detail
    assert any('/search' in (item['affected_url'] or '') for item in findings)
    assert any(line['text'] == 'Claimed by Lab segment' for line in detail['log'])
    assert any(path.endswith('/lease') for path in calls) and calls[-1].endswith('/complete')
    assert client.get(API).json()[0]['last_seen_at'] is not None


def test_requests_outside_the_networks_are_never_sent(client: TestClient, vault: dict, lab_server: str) -> None:
    made = environment(client, vault, networks=('10.99.0.0/16',))
    scan = start(client, vault, f'{lab_server}/', made['environment']['id'])

    asyncio.run(work('http://testserver', made['token'], once=True, transport=relay(client, [])))
    detail = scan_of(client, vault, scan['id'])

    assert detail['status'] == 'completed' and detail['result_summary']['outside_networks'] == ['127.0.0.1']
    assert client.get(f'/api/v1/vaults/{vault["id"]}/findings').json() == []


def test_a_cancel_reaches_the_worker(client: TestClient, vault: dict, lab_server: str) -> None:
    made = environment(client, vault)
    scan = start(client, vault, f'{lab_server}/', made['environment']['id'])
    transport = relay(client, [])
    cancelled = {'sent': False}

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith('/lease') and not cancelled['sent']:
            cancelled['sent'] = True
            client.post(f'/api/v1/vaults/{vault["id"]}/scans/{scan["id"]}/cancel')

        return transport.handler(request)

    asyncio.run(work('http://testserver', made['token'], once=True, transport=httpx.MockTransport(handle)))

    assert scan_of(client, vault, scan['id'])['status'] == 'cancelled'


def test_tokens_vaults_and_agents_are_checked(client: TestClient, vault: dict) -> None:
    made = environment(client, vault)
    other = client.post('/api/v1/vaults', json={'name': 'Other', 'target_domain': 'other.test'}).json()
    target = client.post(f'/api/v1/vaults/{other["id"]}/targets', json={'identifier': 'other.test'}).json()
    agent, _ = issue_token(client, preset='full_access')

    refused = client.post(f'/api/v1/vaults/{other["id"]}/scans', json={'target_id': target['id'], 'environment_id': made['environment']['id']})

    assert refused.status_code == 422 and 'execution environment' in refused.json()['error']['message']
    assert client.post('/api/v1/workers/claim', headers={'Authorization': 'Bearer phx_wrong'}).status_code == 403
    assert client.post('/api/v1/workers/claim', headers=bearer(made['token'])).json() is None
    assert client.get(API, headers=bearer(agent)).status_code == 403
    assert client.post(API, json={'name': 'x', 'vault_ids': [vault['id']], 'networks': ['not a network']}).status_code == 422

    rotated = client.post(f'{API}/{made["environment"]["id"]}/rotate').json()

    assert client.post('/api/v1/workers/claim', headers=bearer(made['token'])).status_code == 403
    assert client.post('/api/v1/workers/claim', headers=bearer(rotated['token'])).status_code == 200

    client.patch(f'{API}/{made["environment"]["id"]}', json={'enabled': False})

    assert client.post('/api/v1/workers/claim', headers=bearer(rotated['token'])).status_code == 403
    assert client.delete(f'{API}/{made["environment"]["id"]}').status_code == 204


def test_networks_are_canonical_and_checked() -> None:
    assert parse_networks(['10.0.0.5', '10.0.0.0/8 ', '10.0.0.0/8']) == ['10.0.0.0/8', '10.0.0.5/32']
    assert allows(['10.0.0.0/8'], '10.2.3.4') and not allows(['10.0.0.0/8'], '192.168.0.1') and not allows(['10.0.0.0/8'], 'nope')

    with pytest.raises(ValueError):
        parse_networks([])
