"""
Redaction settings tests: the REST route that is the only way to change
the MCP and export redaction policies, and the refusals that keep agents
from changing them.
"""

import asyncio

from fastapi.testclient import TestClient

from app.core.exceptions import PermissionDeniedError
from app.core.redaction import agent_call
from app.schemas.settings import RedactionSettingsUpdate
from app.services.setting_service import SettingService
from tests.test_mcp_redaction import DEFAULTS, set_policy


def test_policy_route_defaults_validation_and_event(client: TestClient) -> None:
    """
    The REST route returns the defaults, validates changes, keeps an
    omitted policy, persists and announces `settings.updated`.
    """

    assert client.get('/api/v1/settings/redaction').json() == DEFAULTS

    assert client.put('/api/v1/settings/redaction', json={'mcp': {'mode': 'everything'}}).status_code == 422
    assert client.put('/api/v1/settings/redaction', json={'export': {'mode': 'redact', 'extra': 1}}).status_code == 422
    assert client.put('/api/v1/settings/redaction', json={'unknown': {}}).status_code == 422

    bus = client.app.state.container.bus
    inbox = bus.subscribe()

    changed = set_policy(client, export={'mode': 'ask'})

    event = client.portal.call(asyncio.wait_for, inbox.get(), 5)
    inbox.close()

    assert changed == {**DEFAULTS, 'export': {'mode': 'ask'}}
    assert client.get('/api/v1/settings/redaction').json() == changed
    assert event.type == 'settings.updated'
    assert event.data == {'key': 'redaction', 'value': changed}


def test_policy_route_refuses_mcp_transport(client: TestClient) -> None:
    """
    A policy change carrying MCP transport headers is refused.
    """

    for header in ('MCP-Protocol-Version', 'Mcp-Session-Id'):
        response = client.put('/api/v1/settings/redaction', json={'mcp': {'mode': 'reveal'}}, headers={header: '2026-07-28'})

        assert response.status_code == 403
        assert response.json()['error']['code'] == 'permission_denied'

    assert client.get('/api/v1/settings/redaction').json() == DEFAULTS


def test_agent_cannot_change_policy_in_process(client: TestClient) -> None:
    """
    Inside an MCP call the settings service refuses policy writes, through
    the dedicated method and the generic setter alike.
    """

    async def attempt() -> list:
        """
        Try both write paths as an agent.
        """

        errors = []

        async with client.app.state.container.session_factory() as session:
            service = SettingService(session, client.app.state.container.bus)

            with agent_call():
                for write in (
                    lambda: service.set_redaction(RedactionSettingsUpdate.model_validate({'mcp': {'mode': 'reveal'}})),
                    lambda: service.set('redaction.mcp', {'mode': 'reveal', 'allow_reveal_argument': True}),
                ):
                    try:
                        await write()

                    except PermissionDeniedError as error:
                        errors.append(error.code)

        return errors

    assert client.portal.call(attempt) == ['permission_denied', 'permission_denied']
    assert client.get('/api/v1/settings/redaction').json() == DEFAULTS
