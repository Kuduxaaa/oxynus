"""
Persisted upstream TLS verification policy.

The policy is stored under the `proxy.tls` setting through `SettingService`
and applies to the intercepting proxy, the replay tool and scans. Without a
saved value every upstream certificate is verified.
"""

from app.core.exceptions import InvalidValueError
from app.core.tls import UpstreamTLSPolicy
from app.schemas.upstream_tls import UpstreamTLSSettings, UpstreamTLSUpdate
from app.services.base import BaseService
from app.services.setting_service import SettingService


TLS_SETTING = 'proxy.tls'


def settings_view(policy: UpstreamTLSPolicy) -> UpstreamTLSSettings:
    """
    API representation of a policy.

    Args:
        policy: Policy in effect.

    Returns:
        UpstreamTLSSettings.
    """

    return UpstreamTLSSettings(
        allow_insecure = policy.allow_insecure,
        insecure_hosts = list(policy.insecure_hosts),
        ca_bundle      = policy.ca_bundle,
        verify_default = not policy.allow_insecure,
    )


class UpstreamTLSService(BaseService):
    """
    Read and replace the upstream TLS policy.
    """

    @property
    def settings(self) -> SettingService:
        """
        Setting service bound to this unit of work.
        """

        return SettingService(self.session, self.bus)

    async def policy(self) -> UpstreamTLSPolicy:
        """
        The saved policy.

        Returns:
            Policy from `proxy.tls`, or the default (verify everything).
        """

        return UpstreamTLSPolicy.from_value(await self.settings.get(TLS_SETTING))

    async def replace(self, payload: UpstreamTLSUpdate) -> UpstreamTLSPolicy:
        """
        Validate and save a new policy.

        Args:
            payload: New settings (full replacement).

        Returns:
            The saved policy.

        Raises:
            InvalidValueError: If the CA bundle cannot be used or a pattern
                is invalid.
        """

        try:
            policy = UpstreamTLSPolicy.build(
                allow_insecure = payload.allow_insecure,
                insecure_hosts = payload.insecure_hosts,
                ca_bundle      = payload.ca_bundle,
            )

        except ValueError as error:
            raise InvalidValueError(str(error), details={'setting': TLS_SETTING}) from error

        await self.settings.set(TLS_SETTING, policy.to_value())

        return policy
