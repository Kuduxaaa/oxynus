"""
Vault appearance: a colour set at creation, changed or cleared later;
a picture uploaded by the user, recognised from its bytes and limited in
size, served with a versioned address and safe headers; a picture taken
from the linked program when its vault is created and on request,
downloaded over HTTPS only; agents refused.
"""

import base64

import httpx

from fastapi.testclient import TestClient

from tests.agent_support import bearer, default_token
from tests.bounty_fixtures import HackerOneFixture, program, scope


PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64

BASE = '/api/v1/bounty'


def encoded(data: bytes) -> str:
    return 'data:image/png;base64,' + base64.b64encode(data).decode()


def test_colour_and_uploaded_picture(client: TestClient) -> None:
    vault = client.post('/api/v1/vaults', json={'name': 'Acme', 'target_domain': 'acme.test', 'avatar_color': '#3a7bd5'}).json()

    assert vault['avatar_color'] == '#3a7bd5' and vault['avatar_version'] is None
    assert client.patch(f'/api/v1/vaults/{vault["id"]}', json={'avatar_color': 'red'}).status_code == 422
    assert client.patch(f'/api/v1/vaults/{vault["id"]}', json={'avatar_color': ''}).json()['avatar_color'] is None

    url = f'/api/v1/vaults/{vault["id"]}/avatar'

    assert client.get(url).status_code == 404
    assert client.put(url, json={'data': encoded(b'<svg onload=alert(1)>' + b' ' * 8)}).status_code == 422
    assert client.put(url, json={'data': encoded(PNG + b'\x00' * 300_000)}).status_code == 422
    assert client.put(url, json={'data': encoded(PNG)}, headers=bearer(default_token(client))).status_code == 403

    first = client.put(url, json={'data': encoded(PNG)}).json()['avatar_version']
    served = client.get(url)

    assert served.status_code == 200 and served.content == PNG and served.headers['content-type'] == 'image/png'
    assert served.headers['x-content-type-options'] == 'nosniff' and "default-src 'none'" in served.headers['content-security-policy']
    assert client.put(url, json={'data': base64.b64encode(PNG).decode()}).json()['avatar_version'] == first + 1

    assert client.delete(url).json()['avatar_version'] is None
    assert client.get(url).status_code == 404


def test_picture_from_the_linked_program(client: TestClient) -> None:
    server = HackerOneFixture(programs=[program('acme', 'Acme', identifier='1', profile_picture='https://pictures.example/acme')], scopes={'acme': [scope('11', 'URL', 'https://api.acme.test')]})
    client.app.state.container.bounty_transport = server.transport()
    account = client.post(f'{BASE}/accounts', json={'label': 'Main', 'username': 'alice', 'token': 'tok'}).json()

    client.post(f'{BASE}/accounts/{account["id"]}/sync')
    program_id = client.get(f'{BASE}/directory').json()['items'][0]['id']
    client.post(f'{BASE}/programs/{program_id}/refresh')
    requests: list = []

    def pictures(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))

        if request.url.path == '/acme':
            return httpx.Response(302, headers={'location': 'https://cdn.example/acme.png'})

        return httpx.Response(200, content=PNG)

    client.app.state.container.avatar_transport = httpx.MockTransport(pictures)
    vault_id = client.post(f'{BASE}/programs/{program_id}/vault', json={'confirm': True}).json()['vault_id']

    assert client.get(f'/api/v1/vaults/{vault_id}').json()['avatar_version'] == 1
    assert requests == ['https://pictures.example/acme', 'https://cdn.example/acme.png']
    assert client.post(f'/api/v1/vaults/{vault_id}/avatar/program').json()['avatar_version'] == 2
    assert client.get(f'/api/v1/vaults/{vault_id}/avatar').content == PNG

    client.app.state.container.avatar_transport = httpx.MockTransport(lambda request: httpx.Response(302, headers={'location': 'http://plain.example/acme.png'}))

    assert client.post(f'/api/v1/vaults/{vault_id}/avatar/program').status_code == 422

    other = client.post('/api/v1/vaults', json={'name': 'Other', 'target_domain': 'other.test'}).json()

    assert client.post(f'/api/v1/vaults/{other["id"]}/avatar/program').status_code == 404
