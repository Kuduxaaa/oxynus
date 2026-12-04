"""
Program pictures: flagged on the program, downloaded once over HTTPS and
served from Phantom with safe headers, a failed download remembered and
retried only after a week, a new address downloaded again, agents
refused.
"""

from datetime import datetime, timedelta, timezone

import httpx

from fastapi.testclient import TestClient

from app.models.program_picture import ProgramPicture
from app.services.bounty_pictures import RETRY_AFTER, usable
from tests.agent_support import bearer, default_token
from tests.bounty_fixtures import HackerOneFixture, program, scope


PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64

BASE = '/api/v1/bounty'


def connect(client: TestClient, server: HackerOneFixture) -> None:
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'label': 'Main', 'username': 'alice', 'token': 'tok'}).json()
    client.post(f'{BASE}/accounts/{account["id"]}/sync')


def test_pictures_are_downloaded_once_and_served(client: TestClient) -> None:
    server = HackerOneFixture(
        programs = [program('acme', 'Acme', identifier='1', profile_picture='https://pictures.example/acme'), program('bare', 'Bare', identifier='2')],
        scopes   = {'acme': [scope('11', 'URL', 'https://api.acme.test')], 'bare': []},
    )
    connect(client, server)
    items = {item['handle']: item for item in client.get(f'{BASE}/directory').json()['items']}

    assert items['acme']['has_picture'] is True and items['bare']['has_picture'] is False

    requests: list = []

    def pictures(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))

        return httpx.Response(200, content=PNG)

    client.app.state.container.avatar_transport = httpx.MockTransport(pictures)
    url = f'{BASE}/programs/{items["acme"]["id"]}/picture'
    served = client.get(url)

    assert served.status_code == 200 and served.content == PNG and served.headers['content-type'] == 'image/png'
    assert served.headers['x-content-type-options'] == 'nosniff' and "default-src 'none'" in served.headers['content-security-policy']
    assert 'max-age' in served.headers['cache-control']
    assert client.get(url).content == PNG
    assert requests == ['https://pictures.example/acme']

    assert client.get(f'{BASE}/programs/{items["bare"]["id"]}/picture').status_code == 404
    assert client.get(f'{BASE}/programs/999999/picture').status_code == 404
    assert client.get(url, headers=bearer(default_token(client))).status_code == 403


def test_a_failed_download_is_remembered_and_a_new_address_fetched(client: TestClient) -> None:
    server = HackerOneFixture(programs=[program('acme', 'Acme', identifier='1', profile_picture='https://pictures.example/old')], scopes={'acme': []})
    connect(client, server)
    program_id = client.get(f'{BASE}/directory').json()['items'][0]['id']
    url = f'{BASE}/programs/{program_id}/picture'
    requests: list = []

    def refused(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))

        return httpx.Response(302, headers={'location': 'http://plain.example/acme.png'})

    client.app.state.container.avatar_transport = httpx.MockTransport(refused)

    assert client.get(url).status_code == 404
    assert client.get(url).status_code == 404
    assert requests == ['https://pictures.example/old']

    server.programs = [program('acme', 'Acme', identifier='1', profile_picture='https://pictures.example/new')]
    client.post(f'{BASE}/accounts/{client.get(f"{BASE}/accounts").json()[0]["id"]}/sync')
    client.app.state.container.avatar_transport = httpx.MockTransport(lambda request: httpx.Response(200, content=PNG))

    assert client.get(url).content == PNG


def test_a_failure_is_retried_after_a_week() -> None:
    now = datetime.now(timezone.utc)
    failed = ProgramPicture(program_id=1, data=None, mime=None, source_url='https://pictures.example/a', fetched_at=now - timedelta(days=1))

    assert usable(failed, 'https://pictures.example/a', now)
    assert not usable(failed, 'https://pictures.example/b', now)

    failed.fetched_at = (now - RETRY_AFTER - timedelta(minutes=1)).replace(tzinfo=None)

    assert not usable(failed, 'https://pictures.example/a', now)
    assert usable(ProgramPicture(program_id=1, data=PNG, mime='image/png', source_url='https://pictures.example/a', fetched_at=now - RETRY_AFTER * 4), 'https://pictures.example/a', now)
