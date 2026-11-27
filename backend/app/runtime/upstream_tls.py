"""
Upstream TLS policy of the running proxy.

The proxy reads the policy for every new upstream connection, so it is kept
in memory here: loaded from the `proxy.tls` setting when the runtime opens
and replaced as a whole when the settings change. Replay and scans read the
saved setting directly through `UpstreamTLSService`, so all three use the
same policy.
"""

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.events import EventBus
from app.core.tls import DEFAULT_POLICY, UpstreamTLSPolicy
from app.schemas.upstream_tls import UpstreamTLSSettings, UpstreamTLSUpdate
from app.services.upstream_tls_service import UpstreamTLSService, settings_view
from app.utils.logger import logger


class UpstreamTLSRuntime:
    """
    In-memory copy of the upstream TLS policy.

    Attributes:
        policy: Policy applied to new upstream connections.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession], bus: EventBus):
        self._session_factory = session_factory
        self._bus = bus

        self.policy: UpstreamTLSPolicy = DEFAULT_POLICY

    async def load(self) -> None:
        """
        Load the saved policy; verification stays on if it cannot be read.
        """

        try:
            async with self._session_factory() as session:
                self.policy = await UpstreamTLSService(session, self._bus).policy()

        except SQLAlchemyError:
            logger.warning('Cannot read saved upstream TLS settings; verifying every host', exc_info=True)

            return

        self._warn_if_insecure()

    def settings(self) -> UpstreamTLSSettings:
        """
        Settings in effect.

        Returns:
            UpstreamTLSSettings.
        """

        return settings_view(self.policy)

    async def configure(self, payload: UpstreamTLSUpdate) -> UpstreamTLSSettings:
        """
        Validate, persist and apply new settings.

        Connections already open keep the policy they were opened with; new
        connections use the new one.

        Args:
            payload: Full replacement of the settings.

        Returns:
            Settings in effect.

        Raises:
            InvalidValueError: If the settings are invalid.
        """

        async with self._session_factory() as session:
            self.policy = await UpstreamTLSService(session, self._bus).replace(payload)

        self._warn_if_insecure()

        return self.settings()

    def _warn_if_insecure(self) -> None:
        """
        Log when verification is switched off globally.
        """

        if self.policy.allow_insecure:
            logger.warning('Upstream TLS verification is OFF for every host (proxy.tls allow_insecure)')
