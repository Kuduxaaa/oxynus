"""
Shared plumbing of the provider services: repositories, the credential
store, lookups, the egress rule and adapter of a provider, and API
representations.
"""

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.providers import Adapter, ProviderConfig
from app.core.agents.egress import EgressRule
from app.core.agents.permissions import GrantSet
from app.core.agents.presets import matching_preset
from app.core.events import EventBus
from app.core.exceptions import NotFoundError
from app.models import AgentToken, AiProvider
from app.repositories import AgentRepository, AgentTokenRepository, AiProviderRepository, AiUsageRepository
from app.runtime.agents import AgentRuntime
from app.runtime.provider_state import ProviderState
from app.schemas.providers import LastTest, ProviderRead
from app.services.base import BaseService
from app.services.providers.policy import user_grants
from app.services.providers.secrets import FernetSecretStore, SecretStore


PROVIDER_EVENT = 'ai.provider.updated'


class ProviderAccess(BaseService):
    """
    Base of the provider services.

    Attributes:
        runtime: Agent runtime (settings, open streams).
        state: Provider runtime state (ports, adapters, tools, turns).
        secrets: Credential store.
    """

    def __init__(self, session: AsyncSession, bus: EventBus, runtime: AgentRuntime, state: ProviderState, secrets: Optional[SecretStore] = None):
        super().__init__(session, bus)

        self.runtime = runtime
        self.state = state
        self.secrets = secrets or FernetSecretStore(session, runtime.settings)

    @property
    def providers(self) -> AiProviderRepository:
        """
        Provider repository.
        """

        return AiProviderRepository(self.session)

    @property
    def usage(self) -> AiUsageRepository:
        """
        Usage repository.
        """

        return AiUsageRepository(self.session)

    @property
    def tokens(self) -> AgentTokenRepository:
        """
        Token repository (provider grant tokens).
        """

        return AgentTokenRepository(self.session)

    @property
    def agents(self) -> AgentRepository:
        """
        Agent repository.
        """

        return AgentRepository(self.session)

    async def provider(self, provider_id: int) -> AiProvider:
        """
        A provider by id.

        Raises:
            NotFoundError: It does not exist.
        """

        found = await self.providers.get(provider_id)

        if found is None:
            raise NotFoundError('Provider', provider_id)

        return found

    async def grant_token(self, provider: AiProvider) -> Optional[AgentToken]:
        """
        The internal token holding a provider's grants.
        """

        return await self.tokens.get(provider.token_id) if provider.token_id is not None else None

    def rule(self, provider: AiProvider) -> EgressRule:
        """
        The egress rule of a provider.
        """

        return EgressRule(
            mode          = 'local' if provider.mode == 'local' else 'remote',
            host          = provider.local_host,
            port          = provider.local_port,
            refused_ports = self.state.refused_ports(),
        )

    async def adapter(self, provider: AiProvider) -> Adapter:
        """
        The adapter of a provider, with its credential.
        """

        config = ProviderConfig(
            base_url = provider.base_url,
            api_key  = await self.secrets.get(provider.id),
            rule     = self.rule(provider),
            timeout  = float(provider.timeout_seconds or 60),
            resolve  = self.state.resolve,
        )

        return self.state.adapter_factory(provider.kind, config)

    async def read(self, provider: AiProvider) -> ProviderRead:
        """
        API representation, never the credential.
        """

        token = await self.grant_token(provider)
        agent = await self.agents.get(provider.agent_id) if provider.agent_id is not None else None
        grants = GrantSet.parse(token.grants or {}) if token is not None else GrantSet()
        shown = user_grants(grants)
        capabilities = self.state.adapter_factory(provider.kind, ProviderConfig(provider.base_url, None, self.rule(provider))).capabilities

        return ProviderRead(
            id                         = provider.id,
            agent_id                   = agent.public_id if agent is not None else None,
            kind                       = provider.kind,
            display_name               = provider.display_name,
            base_url                   = provider.base_url,
            mode                       = provider.mode,
            local_host                 = provider.local_host,
            local_port                 = provider.local_port,
            model                      = provider.model,
            context_limit              = provider.context_limit,
            max_output_tokens          = provider.max_output_tokens,
            timeout_seconds            = provider.timeout_seconds,
            price_input_per_mtok       = provider.price_input_per_mtok,
            price_output_per_mtok      = provider.price_output_per_mtok,
            budget_conversation_tokens = provider.budget_conversation_tokens,
            budget_daily_tokens        = provider.budget_daily_tokens,
            enabled                    = bool(provider.enabled),
            has_secret                 = await self.secrets.has(provider.id),
            secret_last4               = provider.secret_hint or None,
            capabilities               = capabilities.to_json(),
            grants                     = shown.to_json(),
            preset                     = matching_preset(shown),
            auto_approve               = list(token.auto_approve or []) if token is not None else [],
            last_test                  = LastTest(at=provider.last_test_at, ok=provider.last_test_ok, code=provider.last_test_code, message=provider.last_test_error),
            created_at                 = provider.created_at,
            updated_at                 = provider.updated_at,
        )
