"""
A provider's credential and grants (user only).

The credential is encrypted at once and never read back through the API
(`has_secret` and its last four characters at most). The grants are the
provider agent's, chosen like a token's (a preset or the matrix), plus
the grants it may use without asking. Changing them stops the provider's
work under the old authorization, as for a token.
"""

from app.core.agents.permissions import GrantSet
from app.core.agents.presets import preset
from app.core.exceptions import InvalidValueError
from app.models import AiProvider
from app.schemas.providers import ProviderGrantsUpdate, ProviderRead
from app.services.agents import refuse_agents
from app.services.providers.policy import checked_auto_approve
from app.services.providers.provider_service import ProviderService
from app.services.providers.secrets import hint


class ProviderSettingsService(ProviderService):
    """
    Credential and grant use cases.
    """

    async def set_secret(self, provider_id: int, value: str) -> ProviderRead:
        """
        Store or replace a provider's credential.

        Raises:
            InvalidValueError: The credential is empty.
        """

        refuse_agents('provider.secret')

        provider = await self.provider(provider_id)

        await self.store_secret(provider, value)
        await self.audit('provider.secret.set', provider)
        await self.commit()
        await self.announced(provider, 'secret')

        return await self.read(provider)

    async def clear_secret(self, provider_id: int) -> ProviderRead:
        """
        Forget a provider's credential.
        """

        refuse_agents('provider.secret')

        provider = await self.provider(provider_id)

        await self.secrets.delete(provider.id)
        await self.providers.update(provider, {'secret_hint': None})
        await self.audit('provider.secret.clear', provider)
        await self.commit()
        await self.announced(provider, 'secret')

        return await self.read(provider)

    async def store_secret(self, provider: AiProvider, value: str) -> None:
        """
        Encrypt the credential and keep its hint, in this transaction.
        """

        value = value.strip()

        if not value:
            raise InvalidValueError('The credential is empty', details={'field': 'value'})

        await self.secrets.set(provider.id, value)
        await self.providers.update(provider, {'secret_hint': hint(value) or None})

    async def update_grants(self, provider_id: int, payload: ProviderGrantsUpdate) -> ProviderRead:
        """
        Change the provider agent's grants and what it may do without
        asking; grants it loses are dropped from the second list.

        Raises:
            InvalidValueError: Unknown preset or grant; an auto-approved
                grant that is not granted or is a read.
        """

        refuse_agents('provider.grants')

        provider = await self.provider(provider_id)
        token = await self.grant_token(provider)

        if token is None:
            raise InvalidValueError('This provider has no grants to change', details={'provider_id': provider_id})

        current = GrantSet.parse(token.grants or {})
        chosen = current

        if payload.grants is not None:
            chosen = GrantSet.parse(payload.grants)

        elif payload.preset is not None:
            try:
                chosen = preset(payload.preset).grants

            except KeyError:
                raise InvalidValueError(f'Unknown preset {payload.preset}', details={'field': 'preset'}) from None

        wanted = payload.auto_approve if payload.auto_approve is not None else [key for key in token.auto_approve or [] if allowed(chosen, key)]
        auto = checked_auto_approve(chosen, wanted)
        changed = chosen != current or auto != sorted(token.auto_approve or [])

        await self.tokens.update(token, {'grants': chosen.to_json(), 'auto_approve': auto})

        bridge = await self.withdrawn(provider) if chosen != current else None

        await self.audit('provider.grants', provider)
        await self.commit()

        if bridge is not None:
            await bridge.publish()
            self.stop_turns(provider)

        if changed:
            await self.announced(provider, 'grants')

        return await self.read(provider)


def allowed(chosen: GrantSet, key: str) -> bool:
    """
    Whether a kept "without asking" grant is still granted.
    """

    try:
        checked_auto_approve(chosen, [key])

    except InvalidValueError:
        return False

    return True
