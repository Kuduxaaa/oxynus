"""
Agent token helpers shared by the MCP tests.

Tokens are issued through the real token service of the running test
application, exactly like the Connections interface does. `default_token`
issues one Full research token on every vault per application and keeps
it on the application state, so existing MCP tests act as a fully granted
agent; tests about permissions issue their own tokens.
"""

from datetime import datetime
from typing import Dict, Iterable, List, Optional, Tuple

from fastapi.testclient import TestClient

from app.core.agents.presets import FULL_RESEARCH
from app.schemas.connections import TokenCreate
from app.services.agents import AgentServices


def issue_token(
    client:     TestClient,
    name:       str = 'Test agent',
    preset:     Optional[str] = None,
    grants:     Optional[Dict[str, List[str]]] = None,
    all_vaults: bool = True,
    vault_ids:  Iterable[int] = (),
    expires_at: Optional[datetime] = None,
) -> Tuple[str, dict]:
    """
    Issue a token through the token service.

    Returns:
        (plaintext, token as listed).
    """

    payload = TokenCreate(
        name       = name,
        preset     = preset,
        grants     = grants,
        all_vaults = all_vaults,
        vault_ids  = list(vault_ids),
        expires_at = expires_at,
    )

    async def create():
        """
        Run the use case in its own unit of work.
        """

        container = client.app.state.container

        async with container.session_factory() as session:
            return await AgentServices(session, container.bus, container.agents).tokens.create(payload)

    issued = client.portal.call(create)

    return issued.plaintext, issued.token.model_dump(mode='json')


def default_token(client: TestClient) -> str:
    """
    The application's Full research token on every vault.
    """

    state = client.app.state

    if getattr(state, 'test_token', None) is None:
        state.test_token, _token = issue_token(client, 'Full research (tests)', grants=FULL_RESEARCH.to_json())

    return state.test_token


def bearer(token: str) -> Dict[str, str]:
    """
    The Authorization header for a token.
    """

    return {'Authorization': f'Bearer {token}'}
