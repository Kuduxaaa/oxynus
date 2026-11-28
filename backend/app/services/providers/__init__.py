"""
Model provider use cases (`docs/agents/model-providers.md`).

| Module | Concern |
|---|---|
| `secrets` | The credential store interface and its Fernet implementation |
| `policy` | Provider grants, what is offered, when a call asks first |
| `validation` | Checking a configured endpoint (remote, local authorisation) |
| `access` | Repositories, the egress rule and adapter of a provider, reads |
| `provider_service` | Providers: list, create, change, remove |
| `provider_settings` | Credential and grants |
| `connection_service` | Connection test and model discovery |
| `discovery_service` | Models of a provider before it is saved |
| `usage_service` | Usage records, budgets, the summary |
| `preview_service` | What a conversation will share |
| `turns` | Running a turn: framing, rounds, function calls, Bridge steps |
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.runtime.agents import AgentRuntime
from app.runtime.provider_state import ProviderState
from app.services.providers.access import PROVIDER_EVENT
from app.services.providers.connection_service import ConnectionService
from app.services.providers.discovery_service import DiscoveryService
from app.services.providers.preview_service import PreviewService
from app.services.providers.provider_settings import ProviderSettingsService
from app.services.providers.usage_service import UsageService


class ProviderServices:
    """
    The provider services of one unit of work.

    Attributes:
        providers: Configuration, credential and grants.
        connection: Connection test and model discovery.
        discovery: Models of a draft provider.
        usage: Usage and budgets.
        preview: What a conversation shares.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, runtime: AgentRuntime, state: ProviderState):
        self.providers = ProviderSettingsService(session, bus, runtime, state)
        self.connection = ConnectionService(session, bus, runtime, state)
        self.discovery = DiscoveryService(session, bus, runtime, state)
        self.usage = UsageService(session, bus, runtime, state)
        self.preview = PreviewService(session, bus, runtime, state)


__all__ = ['PROVIDER_EVENT', 'ProviderServices']
