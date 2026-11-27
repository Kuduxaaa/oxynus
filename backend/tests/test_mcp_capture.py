"""
MCP capture and retention tools: read tools agree with REST, prune is a
preview only for agents, and agents can reach neither the retention
policy nor the prune endpoint, directly or through replay.
"""

from typing import Any, List

import pytest

from fastapi.testclient import TestClient
from mcp import Client

from app.core.exceptions import PermissionDeniedError
from app.core.redaction import agent_call
from app.mcp.guards import refuse_workstation_control
from app.schemas.retention import RetentionPolicy
from app.services.capture import RetentionService
from tests.annotations_support import seed_flows, two_vaults, vault_url
from tests.capture_support import API, put_capture, stored_flows
from tests.test_mcp import tool, tool_error


def test_tools_are_read_only(client: TestClient) -> None:
    """
    Every capture and retention tool is hinted read-only: an agent call
    never deletes or changes anything.
    """

    async def listing() -> List[Any]:
        """
        List tools through the SDK client.
        """

        async with Client(client.app.state.mcp) as session:
            return (await session.list_tools()).tools

    tools = {item.name: item for item in client.portal.call(listing)}

    for name in ('proxy_capture_get', 'proxy_retention_get', 'flow_stats', 'flow_prune'):
        assert tools[name].annotations.read_only_hint is True

    assert tools['flow_prune'].input_schema['required'] == ['vault_id']


def test_read_tools_match_rest(client: TestClient) -> None:
    """
    Capture settings, the retention policy and statistics read through
    MCP are the ones REST serves.
    """

    vault_id, _ = two_vaults(client)
    seed_flows(client, vault_id, [{'response_body': b'abc'}])
    put_capture(client, exclude_static=True)
    client.put(f'{API}/proxy/retention', json={'max_flows': 50})

    assert tool(client, 'proxy_capture_get') == client.get(f'{API}/proxy/capture').json()
    assert tool(client, 'proxy_retention_get') == client.get(f'{API}/proxy/retention').json()
    assert tool(client, 'flow_stats', vault_id=vault_id) == client.get(f'{vault_url(vault_id)}/flows/stats').json()


def test_agents_preview_but_never_prune(client: TestClient) -> None:
    """
    A dry run reports what would go and deletes nothing; a real prune is
    refused with permission_denied, while the user can still run it.
    """

    vault_id, _ = two_vaults(client)
    seed_flows(client, vault_id, [{} for _ in range(5)])

    preview = tool(client, 'flow_prune', vault_id=vault_id, max_flows=2)

    assert preview['dry_run'] is True and preview['deleted'] == 3 and preview['limits']['max_flows'] == 2
    assert len(stored_flows(client, vault_id)) == 5

    error = tool_error(client, 'flow_prune', vault_id=vault_id, dry_run=False, max_flows=2)

    assert error['code'] == 'permission_denied' and error['details'] == {'setting': 'proxy.retention'}
    assert len(stored_flows(client, vault_id)) == 5

    assert client.post(f'{vault_url(vault_id)}/flows/prune', json={'limits': {'max_flows': 2}}).json()['deleted'] == 3


def test_agents_cannot_change_the_policy(client: TestClient) -> None:
    """
    Inside an agent call the retention policy cannot be saved.
    """

    async def change() -> None:
        """
        Try to save a policy as an agent.
        """

        async with client.app.state.container.session_factory() as session:
            with agent_call():
                await RetentionService(session, client.app.state.container.bus).replace(RetentionPolicy(enabled=True, max_flows=1))

    with pytest.raises(PermissionDeniedError):
        client.portal.call(change)

    assert client.get(f'{API}/proxy/retention').json()['policy']['enabled'] is False


def test_replay_cannot_reach_retention_or_prune_endpoints() -> None:
    """
    An agent cannot drive the retention policy or a prune through the
    replay tool on a loopback address; other paths stay allowed.
    """

    for url in (
        'http://127.0.0.1:8000/api/v1/proxy/retention',
        'http://localhost:8000/api/v1/vaults/1/flows/prune',
        'http://[::1]:8000/api/v1/vaults/7/flows/prune/',
    ):
        with pytest.raises(PermissionDeniedError):
            refuse_workstation_control(url, '/api/v1')

    refuse_workstation_control('http://127.0.0.1:8000/api/v1/vaults/1/flows/stats', '/api/v1')
    refuse_workstation_control('https://target.test/api/v1/vaults/1/flows/prune', '/api/v1')
