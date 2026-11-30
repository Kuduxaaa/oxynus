"""
MCP resource tests: the read-only resources over the HTTP endpoint, their
redaction and errors, and change notifications on `subscriptions/listen`.
"""

import asyncio
import json

from concurrent.futures import ThreadPoolExecutor
from typing import Any, List

import anyio

from fastapi.testclient import TestClient
from mcp import Client
from mcp.shared.subscriptions import ResourceUpdated

from app.config import Settings
from app.core.agents import GrantSet, Principal, PrincipalKind, acting_as
from app.core.events import Event, InMemoryEventBus
from app.mcp.realtime import EventBridge, resource_uris
from tests.test_mcp import rpc, tool
from tests.test_mcp_redaction import JWT, QUERY_TOKEN, capture, leaks
from tests.test_proxy_intercept import EchoServer, echo, pool  # noqa: F401


RESOURCES = {'phantom://vaults', 'phantom://proxy/status', 'phantom://intercept/queue', 'phantom://bridge/inbox', 'phantom://skills'}

TEMPLATES = {
    'phantom://vault/{vault_id}',
    'phantom://vault/{vault_id}/flows/recent',
    'phantom://vault/{vault_id}/findings',
    'phantom://vault/{vault_id}/scan/{scan_id}',
    'phantom://vault/{vault_id}/scope',
    'phantom://vault/{vault_id}/assets',
    'phantom://vault/{vault_id}/reports',
    'phantom://skills/{skill_id}',
}


def read(client: TestClient, uri: str) -> Any:
    """
    Read a resource over the HTTP endpoint.

    Returns:
        (result or None, error or None).
    """

    response = rpc(client, 'resources/read', {'uri': uri})

    assert response.status_code == 200, response.text

    body = response.json()

    if 'error' in body:
        return None, body['error']

    content = body['result']['contents'][0]

    assert content['mimeType'] == 'application/json'

    return json.loads(content['text']), None


def test_resources_and_templates_are_listed(client: TestClient) -> None:
    """
    Static resources and templates are discoverable with descriptions.
    """

    listed = rpc(client, 'resources/list').json()['result']['resources']
    templates = rpc(client, 'resources/templates/list').json()['result']['resourceTemplates']

    assert {item['uri'] for item in listed} == RESOURCES
    assert {item['uriTemplate'] for item in templates} == TEMPLATES
    assert all(item.get('description') for item in [*listed, *templates])


def test_resources_read_through_the_services_and_redact(
    client:   TestClient,
    vault:    dict,
    echo:     EchoServer,
    settings: Settings,
    pool:     ThreadPoolExecutor,
) -> None:
    """
    Resources return the same state as the REST API, captured data is
    masked, and errors carry the REST error codes.
    """

    vaults, _ = read(client, 'phantom://vaults')
    detail, _ = read(client, f'phantom://vault/{vault["id"]}')

    assert [item['id'] for item in vaults] == [vault['id']]
    assert detail == client.get(f'/api/v1/vaults/{vault["id"]}').json()

    capture(client, vault, echo, settings, pool)

    flows, _ = read(client, f'phantom://vault/{vault["id"]}/flows/recent')
    status, _ = read(client, 'phantom://proxy/status')
    queue, _ = read(client, 'phantom://intercept/queue')

    assert flows['redacted'] is True and len(flows['flows']) == 1
    assert leaks(flows) == []
    assert status['running'] is True and status['vault_id'] == vault['id']
    assert queue['held'] == [] and queue['redacted'] is True

    target = tool(client, 'target_create', vault_id=vault['id'], identifier='127.0.0.1')

    tool(client, 'finding_create', vault_id=vault['id'], target_id=target['id'], title='t', poc=f'Authorization: Bearer {JWT}')

    findings, _ = read(client, f'phantom://vault/{vault["id"]}/findings')

    assert len(findings['findings']) == 1 and leaks(findings) == []

    scan = tool(
        client, 'scan_start',
        vault_id  = vault['id'],
        target_id = target['id'],
        url       = f'{echo.url}/?access_token={QUERY_TOKEN}',
        config    = {'engines': ['crawler'], 'crawl': {'depth': 0, 'max_pages': 1}},
    )

    snapshot, _ = read(client, f'phantom://vault/{vault["id"]}/scan/{scan["id"]}')

    assert snapshot['id'] == scan['id'] and 'log_tail' in snapshot and leaks(snapshot) == []

    _, missing = read(client, 'phantom://vault/999')
    _, malformed = read(client, 'phantom://vault/abc/findings')

    assert json.loads(missing['message'])['error']['code'] == 'not_found'
    assert json.loads(malformed['message'])['error']['code'] == 'invalid_value'

    tool(client, 'proxy_stop')


def test_domain_events_map_to_resource_uris() -> None:
    """
    Each domain event names exactly the resources it changes.
    """

    assert resource_uris(Event('vault.created', {'id': 3})) == {'phantom://vaults', 'phantom://vault/3'}
    assert resource_uris(Event('proxy.flow', {'id': 9}, vault_id=3)) == {'phantom://vault/3/flows/recent'}
    assert resource_uris(Event('finding.updated', {'id': 1}, vault_id=3)) == {'phantom://vault/3', 'phantom://vault/3/findings'}
    assert resource_uris(Event('scan.log', {'scan_id': 5}, vault_id=3)) == {'phantom://vault/3', 'phantom://vault/3/scan/5'}
    assert resource_uris(Event('intercept.held', {'id': 1})) == {'phantom://proxy/status', 'phantom://intercept/queue'}
    assert resource_uris(Event('signature.updated', {'id': 1})) == set()


FULL_AGENT = Principal(PrincipalKind.AGENT, grants=GrantSet.everything(), vault_ids=None, transport='in-process')


def test_listen_stream_notifies_resource_updates(client: TestClient) -> None:
    """
    A 2026-07-28 client listening on resource URIs is told when they
    change, with the URI only, and reads the new state; a burst of changes
    is coalesced and unrelated URIs stay quiet.
    """

    async def scenario() -> List[str]:
        """
        Listen, change state through tools, collect notified URIs.
        """

        received: List[str] = []

        with acting_as(FULL_AGENT):
            async with Client(client.app.state.mcp) as session:
                capabilities = session.session.server_capabilities

                assert capabilities.resources.subscribe is True

                async with session.listen(resource_subscriptions=['phantom://vaults', 'phantom://proxy/status']) as stream:
                    assert set(stream.honored.resource_subscriptions) == {'phantom://vaults', 'phantom://proxy/status'}

                    for name in ('One', 'Two', 'Three'):
                        await session.call_tool('vault_create', {'name': name, 'target_domain': f'{name.lower()}.test'})

                    with anyio.fail_after(5):
                        event = await anext(aiter(stream))

                    assert isinstance(event, ResourceUpdated)
                    received.append(event.uri)

                    result = await session.read_resource('phantom://vaults')

                    assert len(json.loads(result.contents[0].text)) == 3

                    with anyio.move_on_after(0.6):
                        async for event in stream:
                            received.append(event.uri)

        return received

    received = client.portal.call(scenario)

    assert set(received) == {'phantom://vaults'}
    assert client.app.state.mcp._subscriptions._task is None


def test_bridge_coalesces_bursts_and_stops_with_the_last_stream() -> None:
    """
    Many events within the coalescing window produce one update per URI,
    and the pump runs only while a stream is registered.
    """

    async def scenario() -> List[str]:
        """
        Register a listener, emit a burst, collect what is published.
        """

        events = InMemoryEventBus()
        bridge = EventBridge(events, interval=0.1)
        published: List[str] = []

        release = bridge.subscribe(lambda event: published.append(event.uri))

        await asyncio.sleep(0)

        for index in range(20):
            await events.emit('proxy.flow', {'id': index}, vault_id=1)

        await events.emit('proxy.status', {})
        await asyncio.sleep(0.3)

        assert events.subscriber_count == 1

        release()
        release()
        await asyncio.sleep(0.01)

        assert bridge._task is None and events.subscriber_count == 0

        return published

    assert asyncio.run(scenario()) == ['phantom://proxy/status', 'phantom://vault/1/flows/recent']


def test_handshake_era_clients_poll(client: TestClient) -> None:
    """
    A 2025-era client on the stateless endpoint is not offered
    subscriptions (there is no standing stream) but reads resources.
    """

    response = rpc(client, 'initialize', {
        'protocolVersion': '2025-06-18',
        'capabilities':    {},
        'clientInfo':      {'name': 'legacy', 'version': '1'},
    })

    capabilities = response.json()['result']['capabilities']

    assert capabilities['resources'].get('subscribe') in (None, False)

    vaults, error = read(client, 'phantom://vaults')

    assert error is None and vaults == []
