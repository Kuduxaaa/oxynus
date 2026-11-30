"""
The proxy never becomes an open proxy: while the user has chosen an
address other machines can reach, they must authenticate with a password
created once and kept; the local browser never needs it; a deployment
that fixes the address (Docker) asks nothing; agents never see the
password.
"""

import base64

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.agents.context import agent_call
from app.core.proxy.handler.access import authorized, is_local_peer, refusal


def basic(user: str, password: str) -> str:
    return 'Basic ' + base64.b64encode(f'{user}:{password}'.encode()).decode()


def request_from(address: str, header: str = None) -> SimpleNamespace:
    return SimpleNamespace(
        transport = SimpleNamespace(get_extra_info=lambda name: (address, 50000) if name == 'peername' else None),
        headers   = {'Proxy-Authorization': header} if header else {},
    )


def test_only_the_right_password_from_other_machines() -> None:
    secret = 'k3y-material-for-the-proxy'

    assert authorized(basic('phantom', secret), secret)
    assert not authorized(basic('phantom', 'nope'), secret)
    assert not authorized(basic('admin', secret), secret)
    assert not authorized('Bearer x', secret) and not authorized('Basic !!!', secret) and not authorized(None, secret)

    assert is_local_peer(request_from('127.0.0.1')) and is_local_peer(request_from('::1')) and is_local_peer(request_from('::ffff:127.0.0.1'))
    assert not is_local_peer(request_from('192.168.1.20'))

    assert refusal(request_from('127.0.0.1'), secret) is None
    assert refusal(request_from('192.168.1.20', basic('phantom', secret)), secret) is None
    assert refusal(request_from('192.168.1.20'), None) is None

    refused = refusal(request_from('192.168.1.20'), secret)

    assert refused.status == 407 and refused.headers['Proxy-Authenticate'].startswith('Basic realm=')


def test_choosing_an_exposed_address_creates_a_password_once(client: TestClient) -> None:
    proxy = client.app.state.container.proxy

    assert client.get('/api/v1/proxy/settings').json()['proxy_password'] is None

    exposed = client.put('/api/v1/proxy/settings', json={'host': '0.0.0.0', 'port': client.get('/api/v1/proxy/settings').json()['port']}).json()
    again = client.get('/api/v1/proxy/settings').json()

    assert exposed['exposed'] is True and exposed['proxy_user'] == 'phantom' and len(exposed['proxy_password']) >= 16
    assert again['proxy_password'] == exposed['proxy_password']

    async def as_agent() -> dict:
        with agent_call():
            return proxy.listen_settings().model_dump()

    assert client.portal.call(as_agent)['proxy_password'] is None

    local = client.put('/api/v1/proxy/settings', json={'host': '127.0.0.1', 'port': again['port']}).json()

    assert local['proxy_password'] is None and local['proxy_user'] is None
