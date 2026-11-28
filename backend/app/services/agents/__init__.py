"""
Agent identity use cases (`docs/agents/authentication.md`).

| Module | Concern |
|---|---|
| `access` | Repositories, the user-only guard, API representations |
| `status` | Token and agent status from stored facts and the clock |
| `token_service` | Tokens: list, create, change, rotate, revoke (user only) |
| `auth_service` | Bearer authentication and agent identity of MCP requests |
| `registry_service` | Agents: list, rename, disconnect; Overview status |
| `audit_service` | The audit trail: record and page |
| `switch_service` | The MCP server switch (user only) |
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.runtime.agents import AgentRuntime
from app.services.agents.access import AGENT_EVENT, REVOKED_EVENT, TOKEN_EVENT, refuse_agents
from app.services.agents.audit_service import AuditService
from app.services.agents.auth_service import AgentAuthService
from app.services.agents.registry_service import AgentRegistryService
from app.services.agents.switch_service import McpSwitchService
from app.services.agents.token_service import TokenService


class AgentServices:
    """
    The agent services of one unit of work.

    Attributes:
        tokens: Token management.
        auth: Request authentication and identity.
        registry: Agents and the Overview status.
        audit: The audit trail.
        switch: The MCP server switch.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, runtime: AgentRuntime):
        self.tokens = TokenService(session, bus, runtime)
        self.auth = AgentAuthService(session, bus, runtime)
        self.registry = AgentRegistryService(session, bus, runtime)
        self.audit = AuditService(session, bus, runtime)
        self.switch = McpSwitchService(session, bus, runtime)


__all__ = [
    'AGENT_EVENT',
    'AgentServices',
    'REVOKED_EVENT',
    'TOKEN_EVENT',
    'refuse_agents',
]
