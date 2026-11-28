"""
First-run setup (`GET /system/setup`, `POST /system/setup/complete`):
a fresh workstation is not set up; one that already holds vaults is,
and stays so after its vaults are deleted; only the user may finish
setup, agents are refused at the route and in the service.
"""

from fastapi.testclient import TestClient

from app.core.exceptions import PermissionDeniedError
from app.core.redaction.channel import agent_call
from app.services.setting_service import SettingService
from app.services.setup_service import SETUP_SETTING, SetupService
from tests.agent_support import bearer, issue_token


SETUP = '/api/v1/system/setup'

COMPLETE = f'{SETUP}/complete'


def test_fresh_workstation_is_not_set_up(client: TestClient) -> None:
    """
    No vaults and no flag: setup is not complete.
    """

    response = client.get(SETUP)

    assert response.status_code == 200
    assert response.json() == {'completed': False, 'vaults': 0}


def test_existing_vaults_count_as_set_up_and_stick(client: TestClient) -> None:
    """
    An install with vaults is set up; the flag is written on that read,
    so deleting every vault afterwards does not bring the onboarding back.
    """

    vault = client.post('/api/v1/vaults', json={'name': 'Existing', 'target_domain': 'existing.test'}).json()

    assert client.get(SETUP).json() == {'completed': True, 'vaults': 1}

    assert client.delete(f'/api/v1/vaults/{vault["id"]}').status_code == 204
    assert client.get(SETUP).json() == {'completed': True, 'vaults': 0}


def test_user_completes_setup(client: TestClient) -> None:
    """
    The user finishes setup without a vault (for example after skipping
    every optional step); the state is kept.
    """

    response = client.post(COMPLETE)

    assert response.status_code == 200
    assert response.json() == {'completed': True, 'vaults': 0}
    assert client.get(SETUP).json()['completed'] is True


def test_agents_cannot_complete_setup(client: TestClient) -> None:
    """
    Agent transports (bearer token, MCP headers) are refused at the
    route; the service and the generic setting writer refuse inside an
    agent call; setup stays incomplete.
    """

    plaintext, _ = issue_token(client, 'setup-agent')

    with_token = client.post(COMPLETE, headers=bearer(plaintext))
    with_mcp = client.post(COMPLETE, headers={'Mcp-Session-Id': 'x'})

    assert with_token.status_code == 403 and with_mcp.status_code == 403
    assert with_token.json()['error']['details'] == {'setting': SETUP_SETTING}

    async def as_agent() -> list:
        """
        Try both writers on an agent's behalf.
        """

        container = client.app.state.container
        codes = []

        async with container.session_factory() as session:
            with agent_call():
                for attempt in (
                    lambda: SetupService(session, container.bus).complete(),
                    lambda: SettingService(session, container.bus).set(SETUP_SETTING, True),
                ):
                    try:
                        await attempt()

                    except PermissionDeniedError as error:
                        codes.append(error.code)

        return codes

    assert client.portal.call(as_agent) == ['permission_denied', 'permission_denied']
    assert client.get(SETUP).json() == {'completed': False, 'vaults': 0}
