"""
Listing the models of a provider before it is saved, so the Add provider
form can offer them as soon as the base URL and key (or the confirmed
local host and port) are valid.

The endpoint goes through the same checks as saving it (remote egress
rule, local authorisation) and the request through the provider's
adapter and egress guard. Nothing is stored. A stored credential is
reused only for the provider being edited and only while its base URL
is unchanged, so a key is never sent to an address it was not saved for.
"""

import time

from typing import Optional

from app.agents.providers import Adapter, ProviderConfig, preset_of
from app.core.agents.egress import EgressRule
from app.core.exceptions import EgressRefusedError, InvalidValueError, ProviderFailedError
from app.schemas.providers import DraftDiscover, ModelRead, TestResult
from app.services.agents import refuse_agents
from app.services.providers.access import ProviderAccess
from app.services.providers.validation import Authorised, checked_endpoint


DISCOVERY_TIMEOUT = 20.0

MAX_MODELS = 500


async def probe(adapter: Adapter) -> TestResult:
    """
    Reach a provider and list its models; a provider failure is a result,
    never an exception.

    Args:
        adapter: Adapter bound to the provider.

    Returns:
        Whether it worked, the models, the latency.
    """

    started = time.monotonic()

    try:
        models = await adapter.test()
        result = TestResult(ok=True, model_count=len(models), models=[ModelRead(**model.__dict__) for model in models][:MAX_MODELS])

    except ProviderFailedError as error:
        result = TestResult(ok=False, code=error.code, message=error.message)

    except EgressRefusedError as error:
        result = TestResult(ok=False, code='egress_refused', message=error.message)

    result.latency_ms = int((time.monotonic() - started) * 1000)

    return result


class DiscoveryService(ProviderAccess):
    """
    Model discovery for a provider that is not saved yet (or being edited).
    """

    async def discover(self, payload: DraftDiscover) -> TestResult:
        """
        The models a draft provider offers.

        Raises:
            PermissionDeniedError: Called on an agent's behalf.
            InvalidValueError: Unknown kind, refused or unconfirmed endpoint.
            NotFoundError: `provider_id` does not exist.
        """

        refuse_agents('provider.discover')

        preset = preset_of(payload.kind)

        if preset is None:
            raise InvalidValueError(f'Unknown provider kind {payload.kind}', details={'field': 'kind'})

        secret = payload.secret.get_secret_value().strip() if payload.secret is not None else ''
        current: Optional[Authorised] = None
        stored_url: Optional[str] = None

        if payload.provider_id is not None:
            stored = await self.provider(payload.provider_id)
            current = Authorised(stored.base_url, stored.mode, stored.local_host, stored.local_port)
            stored_url = stored.base_url

        refused = self.state.refused_ports()
        endpoint = checked_endpoint(payload.base_url, payload.mode or preset.mode, payload.local_confirmed, refused, current)

        if not secret and payload.provider_id is not None and endpoint.base_url == stored_url:
            secret = await self.secrets.get(payload.provider_id) or ''

        config = ProviderConfig(
            base_url = endpoint.base_url,
            api_key  = secret or None,
            rule     = EgressRule('local' if endpoint.mode == 'local' else 'remote', endpoint.host, endpoint.port, refused),
            timeout  = DISCOVERY_TIMEOUT,
            resolve  = self.state.resolve,
        )

        return await probe(self.state.adapter_factory(payload.kind, config))
