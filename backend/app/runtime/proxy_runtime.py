"""
Proxy runtime.

Owns the embedded intercepting proxy: starts and stops it, decides which
vault captured traffic belongs to, and persists flows. Captured exchanges
arrive through `submit` (the FlowSink contract), are queued without blocking
the proxy, written to the database in small batches and broadcast as
`proxy.flow` events. Status changes are broadcast as `proxy.status`.

The listener address can be changed at runtime and is persisted under the
`proxy.listen` setting, which overrides PROXY_HOST/PROXY_PORT. Binding to
all interfaces or a LAN address exposes the MITM proxy to the network.

Interception is a separate switch owned by `InterceptRuntime`
(`app.runtime.intercept`): the proxy can run with it off. Messages still
held when the listener stops or moves are forwarded unchanged first.
"""

import asyncio

from dataclasses import replace
from typing import Any, Dict, List, Optional

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.events import EventBus
from app.core.exceptions import InvalidStateError, InvalidValueError, NotFoundError, ServiceUnavailableError
from app.core.proxy.capture import CapturedExchange
from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.constants import HOLD_TIMEOUT
from app.core.proxy.intercept import ReleaseReason
from app.core.proxy.interfaces import Interface, is_exposed, local_address_for, local_interfaces
from app.core.proxy.server import ProxyServer
from app.core.scope import ScopePolicy
from app.models import ProxyFlow, Vault
from app.runtime.flows import flow_values, summary
from app.runtime.intercept import InterceptRuntime
from app.schemas.proxy import ProxyInterface, ProxyListenSettings, ProxyStatus
from app.services.setting_service import SettingService
from app.utils.logger import logger


QUEUE_LIMIT = 10_000
BATCH_SIZE = 100
BATCH_WINDOW = 0.05

LISTEN_SETTING = 'proxy.listen'


class ProxyRuntime:
    """
    Lifecycle and capture pipeline of the embedded proxy.
    """

    def __init__(
        self,
        session_factory:   async_sessionmaker[AsyncSession],
        bus:               EventBus,
        settings:          ProxySettings,
        ca_dir:            str,
        advertise_host:    Optional[str] = None,
        advertise_port:    Optional[int] = None,
        intercept_timeout: float = HOLD_TIMEOUT,
        ca_cert_url:       str = '/api/v1/proxy/ca.pem',
    ):
        self._session_factory = session_factory
        self._bus = bus
        self._settings = settings
        self._ca_dir = ca_dir
        self._advertise_host = advertise_host
        self._advertise_port = advertise_port
        self._ca_cert_url = ca_cert_url

        self._certs: Optional[CertManager] = None
        self._server: Optional[ProxyServer] = None
        self._vault_id: Optional[int] = None
        self._error: Optional[str] = None

        self._lock = asyncio.Lock()
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=QUEUE_LIMIT)
        self._writer: Optional[asyncio.Task] = None
        self._dropped = 0

        self.intercept = InterceptRuntime(
            session_factory = session_factory,
            bus             = bus,
            vault_id        = lambda: self._vault_id,
            timeout         = intercept_timeout,
        )

        self.intercept.on_change = self._announce

    @property
    def certs(self) -> CertManager:
        """
        Certificate manager, creating the CA on first use.

        Returns:
            CertManager bound to the configured CA directory.
        """

        if self._certs is None:
            self._certs = CertManager(self._ca_dir)

        return self._certs

    @property
    def running(self) -> bool:
        """
        Whether the listener is active.

        Returns:
            True while a server is bound.
        """

        return self._server is not None and self._server.running

    @property
    def configurable(self) -> bool:
        """
        Whether the listener address may be changed.

        Returns:
            False when PROXY_ADVERTISE_HOST is set: the deployment (Docker)
            fixes the bind address and publishes it through a port map.
        """

        return self._advertise_host is None

    def status(self) -> ProxyStatus:
        """
        Current proxy state.

        Returns:
            ProxyStatus.
        """

        return ProxyStatus(
            running      = self.running,
            host         = self._advertise_host or local_address_for(self._settings.host),
            port         = self._advertise_port or self._settings.port,
            bind_host    = self._settings.host,
            bind_port    = self._settings.port,
            vault_id     = self._vault_id,
            ca_cert_url  = self._ca_cert_url,
            error        = self._error,
            intercepting = self.intercept.enabled,
            held         = len(self.intercept.queue),
        )

    async def open(self) -> None:
        """
        Load the saved listener address and intercept options, and start the
        background flow writer.
        """

        await self._load_listen_setting()
        await self.intercept.load()

        if self._writer is None:
            self._writer = asyncio.create_task(self._write_loop(), name='proxy-flow-writer')

    async def close(self) -> None:
        """
        Stop the proxy, flush pending flows and stop the writer.
        """

        await self.stop()

        if self._writer is not None:
            await self._queue.join()
            self._writer.cancel()

            await asyncio.gather(self._writer, return_exceptions=True)

            self._writer = None

    async def start(self, vault_id: int) -> ProxyStatus:
        """
        Start capturing traffic into a vault.

        Args:
            vault_id: Vault receiving captured flows.

        Returns:
            New status.

        Raises:
            NotFoundError: If the vault does not exist.
            ServiceUnavailableError: If the listener cannot bind.
        """

        await self._ensure_vault(vault_id)

        async with self._lock:
            return await self._start_locked(vault_id)

    async def _start_locked(self, vault_id: int) -> ProxyStatus:
        """
        Start the listener; caller holds the lifecycle lock.

        Args:
            vault_id: Vault receiving captured flows.

        Returns:
            New status.
        """

        self._vault_id = vault_id

        if not self.running:
            try:
                await self._bind_locked()

            except ServiceUnavailableError:
                await self._announce()

                raise

        await self._announce()

        return self.status()

    async def _bind_locked(self) -> None:
        """
        Bind a new listener on the current settings; caller holds the lock.

        Raises:
            ServiceUnavailableError: If the address cannot be bound.
        """

        server = ProxyServer(self._settings, certs=self.certs, sink=self, interceptor=self.intercept)

        try:
            await server.start()

        except OSError as error:
            self._error = f'Cannot listen on {self._settings.host}:{self._settings.port}: {error.strerror or error}'

            raise ServiceUnavailableError(self._error) from error

        self._server = server
        self._error = None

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
            previous = self._settings
            self._settings = replace(previous, host=host, port=port)

            if self.running and (host, port) != (previous.host, previous.port):
                await self._rebind_locked(previous)

            await self._save_listen_setting()

        await self._announce()

        return self.listen_settings()

    async def _rebind_locked(self, previous: ProxySettings) -> None:
        """
        Move the running listener to the current settings.

        Args:
            previous: Settings to restore when binding fails.

        Raises:
            ServiceUnavailableError: If the new address cannot be bound.
        """

        await self.intercept.release(ReleaseReason.STOPPED)
        await self._server.stop()
        self._server = None

        try:
            await self._bind_locked()

        except ServiceUnavailableError as error:
            self._settings = previous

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
            return

        try:
            async with self._session_factory() as session:
                saved = await SettingService(session, self._bus).get(LISTEN_SETTING)

        except SQLAlchemyError:
            logger.warning('Cannot read saved proxy settings; using environment defaults', exc_info=True)

            return

        if self._valid_listen_value(saved):
            self._settings = replace(self._settings, host=saved['host'], port=saved['port'])

    async def _save_listen_setting(self) -> None:
        """
        Persist the current listener address.
        """

        value = {'host': self._settings.host, 'port': self._settings.port}

        async with self._session_factory() as session:
            await SettingService(session, self._bus).set(LISTEN_SETTING, value)

    @staticmethod
    def _valid_listen_value(value: Any) -> bool:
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

    async def stop(self) -> ProxyStatus:
        """
        Stop the listener; captured history is kept.

        Held messages are forwarded unchanged before the listener closes.

        Returns:
            New status.
        """

        async with self._lock:
            if self._server is not None:
                await self.intercept.release(ReleaseReason.STOPPED)
                await self._server.stop()
                self._server = None

                await self._announce()

        return self.status()

    async def set_vault(self, vault_id: int) -> ProxyStatus:
        """
        Route future captured traffic to another vault.

        Args:
            vault_id: Target vault.

        Returns:
            New status.
        """

        await self._ensure_vault(vault_id)
        self._vault_id = vault_id

        await self._announce()

        return self.status()

    def submit(self, exchange: CapturedExchange) -> None:
        """
        FlowSink contract: enqueue a finished exchange without blocking.

        Args:
            exchange: Captured exchange.
        """

        if self._vault_id is None:
            return

        try:
            self._queue.put_nowait((self._vault_id, exchange))

        except asyncio.QueueFull:
            self._dropped += 1

            if self._dropped % 1000 == 1:
                logger.warning('Proxy capture queue full; %d flows dropped so far', self._dropped)

    async def _ensure_vault(self, vault_id: int) -> None:
        """
        Verify that a vault exists.

        Args:
            vault_id: Vault primary key.

        Raises:
            NotFoundError: If it does not exist.
        """

        async with self._session_factory() as session:
            if await session.get(Vault, vault_id) is None:
                raise NotFoundError('Vault', vault_id)

    async def _announce(self) -> None:
        """
        Broadcast the proxy status.
        """

        await self._bus.emit('proxy.status', self.status().model_dump(mode='json'))

    async def _write_loop(self) -> None:
        """
        Persist queued exchanges in batches and broadcast them.
        """

        while True:
            batch = [await self._queue.get()]
            deadline = asyncio.get_running_loop().time() + BATCH_WINDOW

            while len(batch) < BATCH_SIZE:
                timeout = deadline - asyncio.get_running_loop().time()

                if timeout <= 0:
                    break

                try:
                    batch.append(await asyncio.wait_for(self._queue.get(), timeout))

                except asyncio.TimeoutError:
                    break

            try:
                await self._persist(batch)

            except Exception:
                logger.exception('Failed to persist %d captured flows', len(batch))

            finally:
                for _ in batch:
                    self._queue.task_done()

    async def _persist(self, batch: List[tuple]) -> None:
        """
        Store a batch of exchanges and broadcast the new flows.

        Args:
            batch: (vault_id, exchange) tuples.
        """

        policies: Dict[int, Optional[ScopePolicy]] = {}
        flows: List[ProxyFlow] = []

        async with self._session_factory() as session:
            for vault_id, exchange in batch:
                if vault_id not in policies:
                    vault = await session.get(Vault, vault_id)
                    policies[vault_id] = vault.scope if vault is not None else None

                policy = policies[vault_id]

                if policy is None:
                    continue

                flow = ProxyFlow(**flow_values(exchange, vault_id, policy))
                session.add(flow)
                flows.append(flow)

            await session.commit()

        for flow in flows:
            await self._bus.emit('proxy.flow', summary(flow).model_dump(mode='json'), vault_id=flow.vault_id)
