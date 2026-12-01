"""
Listener address of the embedded proxy.

The address is offered from the local interfaces, can be changed while the
proxy runs, and is persisted under the `proxy.listen` setting, which
overrides PROXY_HOST and PROXY_PORT on the next start. `ListenerMixin`
holds the part of `ProxyRuntime` that manages it.

Choosing an address other machines can reach never makes an open proxy:
other machines must authenticate with a password generated once and kept
under `proxy.credential` (user `phantom`); the local browser does not
need it. A deployment that fixes the address (Docker) controls exposure
by publishing the port, so no password is asked there.
"""

import secrets

from dataclasses import replace
from typing import Any, List, Optional, Tuple

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.agents.context import in_agent_call
from app.core.events import EventBus
from app.core.exceptions import InvalidStateError, InvalidValueError, ServiceUnavailableError
from app.core.proxy.config import ProxySettings
from app.core.proxy.intercept import ReleaseReason
from app.core.proxy.interfaces import Interface, is_exposed, local_interfaces
from app.schemas.proxy import ProxyInterface, ProxyListenSettings
from app.services.setting_service import SettingService
from app.utils.logger import logger


LISTEN_SETTING = 'proxy.listen'

CREDENTIAL_SETTING = 'proxy.credential'

PROXY_USER = 'phantom'


def valid_listen_value(value: Any) -> bool:
    """
    Check the shape of a saved listener address.

    Args:
        value: Stored JSON value.

    Returns:
        True for {'host': non-empty str, 'port': 1-65535}.
    """

    if not isinstance(value, dict):
        return False

    host = value.get('host')
    port = value.get('port')

    return isinstance(host, str) and bool(host) and isinstance(port, int) and 1 <= port <= 65535


async def load_listen_address(
    session_factory: async_sessionmaker[AsyncSession],
    bus:             EventBus,
) -> Optional[Tuple[str, int]]:
    """
    Read the saved listener address.

    Args:
        session_factory: Database session factory.
        bus: Event bus.

    Returns:
        Host and port, or None when nothing valid is saved or the database
        cannot be read.
    """

    try:
        async with session_factory() as session:
            saved = await SettingService(session, bus).get(LISTEN_SETTING)

    except SQLAlchemyError:
        logger.warning('Cannot read saved proxy settings; using environment defaults', exc_info=True)

        return None

    if not valid_listen_value(saved):
        return None

    return saved['host'], saved['port']


async def save_listen_address(
    session_factory: async_sessionmaker[AsyncSession],
    bus:             EventBus,
    host:            str,
    port:            int,
) -> None:
    """
    Persist the listener address.

    Args:
        session_factory: Database session factory.
        bus: Event bus.
        host: Bind address.
        port: Bind port.
    """

    async with session_factory() as session:
        await SettingService(session, bus).set(LISTEN_SETTING, {'host': host, 'port': port})


class ListenerMixin:
    """
    Listener address management of `ProxyRuntime`.

    Relies on the runtime's settings, lifecycle lock, server, intercept
    runtime, `_bind_locked` and `_announce`.
    """

    def interfaces(self) -> List[Interface]:
        """
        Addresses the listener may bind to.

        Returns:
            Local interfaces, plus the current bind address when it was set
            from the environment and is not one of them.
        """

        offered = local_interfaces()

        if all(interface.address != self._settings.host for interface in offered):
            offered.append(Interface(self._settings.host, 'Current address'))

        return offered

    def listen_settings(self) -> ProxyListenSettings:
        """
        Listener configuration for the settings screen.

        Returns:
            ProxyListenSettings.
        """

        return ProxyListenSettings(
            host           = self._settings.host,
            port           = self._settings.port,
            configurable   = self.configurable,
            exposed        = is_exposed(self._settings.host),
            interfaces     = [ProxyInterface(address=item.address, label=item.label) for item in self.interfaces()],
            advertise_host = self._advertise_host,
            advertise_port = self._advertise_port,
            proxy_user     = PROXY_USER if self._settings.credential else None,
            proxy_password = self._settings.credential if self._settings.credential and not in_agent_call() else None,
        )

    async def configure(self, host: str, port: int) -> ProxyListenSettings:
        """
        Change and persist the listener address.

        A running listener is moved to the new address under the lifecycle
        lock. If the new address cannot be bound, the previous settings are
        restored, the previous listener is started again and the bind error
        is raised; nothing is persisted. Binding to all interfaces or a LAN
        address exposes the MITM proxy to other machines; `exposed` in the
        result reports it so the UI can warn.

        Args:
            host: One of the offered interface addresses.
            port: TCP port, 1-65535.

        Returns:
            New listener settings.

        Raises:
            InvalidStateError: If the deployment fixes the bind address.
            InvalidValueError: If the host is not an offered interface.
            ServiceUnavailableError: If the new address cannot be bound.
        """

        if not self.configurable:
            raise InvalidStateError('The proxy address is fixed by this deployment (PROXY_ADVERTISE_HOST is set)')

        if host not in {interface.address for interface in self.interfaces()}:
            raise InvalidValueError(f'{host} is not a local interface address', details={'host': host})

        async with self._lock:
            previous = replace(self._settings)
            self._settings.host, self._settings.port = host, port
            await self._apply_credential()

            if self.running and (host, port) != (previous.host, previous.port):
                await self._rebind_locked(previous)

            await self._save_listen_setting()

        await self._announce()

        return self.listen_settings()

    async def _apply_credential(self) -> None:
        """
        Require a password from other machines while the user has chosen an
        exposed address, or always when the deployment asks for it
        (`PROXY_REQUIRE_AUTH`, the server stack); create it once and keep
        it. Set on the settings object in place: the capture runtime holds
        the same object.
        """

        required = getattr(self, '_require_auth', False) or (self.configurable and is_exposed(self._settings.host))

        if not required:
            self._settings.credential = None

            return

        try:
            async with self._session_factory() as session:
                service = SettingService(session, self._bus)
                stored = await service.get(CREDENTIAL_SETTING)

                if not isinstance(stored, str) or len(stored) < 16:
                    stored = secrets.token_urlsafe(18)
                    await service.set(CREDENTIAL_SETTING, stored)

        except SQLAlchemyError:
            logger.warning('Cannot read the proxy password; refusing other machines until it can', exc_info=True)
            stored = secrets.token_urlsafe(18)

        self._settings.credential = stored

    async def _rebind_locked(self, previous: ProxySettings) -> None:
        """
        Move the running listener to the current settings. The settings
        object is changed in place, never replaced: the capture runtime and
        the handler hold the same object.

        Args:
            previous: A copy of the settings to restore when binding fails.

        Raises:
            ServiceUnavailableError: If the new address cannot be bound.
        """

        await self.intercept.release(ReleaseReason.STOPPED)
        await self._server.stop()
        self._server = None

        try:
            await self._bind_locked()

        except ServiceUnavailableError as error:
            self._settings.host, self._settings.port, self._settings.credential = previous.host, previous.port, previous.credential

            try:
                await self._bind_locked()

            except ServiceUnavailableError:
                logger.warning('Proxy could not return to %s:%d after a failed move', previous.host, previous.port)

            await self._announce()

            raise error

    async def _load_listen_setting(self) -> None:
        """
        Apply the saved listener address, if any and if configurable.
        """

        if not self.configurable:
            await self._apply_credential()

            return

        saved = await load_listen_address(self._session_factory, self._bus)

        if saved is not None:
            self._settings.host, self._settings.port = saved[0], saved[1]

        await self._apply_credential()

    async def _save_listen_setting(self) -> None:
        """
        Persist the current listener address.
        """

        await save_listen_address(self._session_factory, self._bus, self._settings.host, self._settings.port)
