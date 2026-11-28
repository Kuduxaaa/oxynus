"""
Reaching a provider from the settings: the connection test and model
discovery. Both go through the provider's adapter and egress guard; the
result of a test is kept on the provider (when, whether it worked, the
error code and a message safe to show).
"""

import time

from typing import List

from app.core.exceptions import EgressRefusedError, ProviderFailedError
from app.schemas.providers import ModelRead, TestResult
from app.services.agents import refuse_agents
from app.services.agents.status import utc_now
from app.services.providers.access import ProviderAccess


class ConnectionService(ProviderAccess):
    """
    Connection test and model discovery.
    """

    async def test(self, provider_id: int) -> TestResult:
        """
        Reach the provider with its credential and list its models.
        Never raises for a provider failure: the result says what failed.
        """

        refuse_agents('provider.test')

        provider = await self.provider(provider_id)
        adapter = await self.adapter(provider)
        started = time.monotonic()

        try:
            models = await adapter.test()
            result = TestResult(ok=True, model_count=len(models), models=[ModelRead(**model.__dict__) for model in models][:500])

        except ProviderFailedError as error:
            result = TestResult(ok=False, code=error.code, message=error.message)

        except EgressRefusedError as error:
            result = TestResult(ok=False, code='egress_refused', message=error.message)

        result.latency_ms = int((time.monotonic() - started) * 1000)

        await self.providers.update(provider, {
            'last_test_at':    utc_now(),
            'last_test_ok':    result.ok,
            'last_test_code':  result.code,
            'last_test_error': result.message,
        })

        await self.commit()
        await self.announce('ai.provider.updated', {'id': provider.id, 'action': 'tested'})

        return result

    async def models(self, provider_id: int) -> List[ModelRead]:
        """
        The models the provider offers now.

        Raises:
            ProviderFailedError: The provider refused or failed.
            EgressRefusedError: The destination is refused.
        """

        refuse_agents('provider.models')

        provider = await self.provider(provider_id)
        adapter = await self.adapter(provider)

        return [ModelRead(**model.__dict__) for model in await adapter.list_models()]
