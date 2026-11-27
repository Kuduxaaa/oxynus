"""
Proxy runtime.

Owns the embedded intercepting proxy: starts and stops it, decides which
vault captured traffic belongs to, and persists flows. Captured exchanges
arrive through `submit` (the FlowSink contract), are queued without blocking
the proxy, written to the database in small batches and broadcast as
`proxy.flow` events. Status changes are broadcast as `proxy.status`.
"""

import asyncio

from typing import Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.events import EventBus
from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.core.proxy.capture import CapturedExchange
from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.server import ProxyServer
from app.core.scope import ScopePolicy
from app.models import ProxyFlow, Vault
from app.runtime.flows import flow_values, summary
from app.schemas.proxy import ProxyStatus
from app.utils.logger import logger


QUEUE_LIMIT = 10_000
BATCH_SIZE = 100
BATCH_WINDOW = 0.05


class ProxyRuntime:
    """
    Lifecycle and capture pipeline of the embedded proxy.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        bus:             EventBus,
        settings:        ProxySettings,
        ca_dir:          str,
        advertise_host:  Optional[str] = None,
        advertise_port:  Optional[int] = None,
    ):
        self._session_factory = session_factory
        self._bus = bus
        self._settings = settings
        self._ca_dir = ca_dir
        self._advertise_host = advertise_host or settings.host
        self._advertise_port = advertise_port or settings.port

        self._certs: Optional[CertManager] = None
        self._server: Optional[ProxyServer] = None
        self._vault_id: Optional[int] = None
        self._error: Optional[str] = None

        self._lock = asyncio.Lock()
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=QUEUE_LIMIT)
        self._writer: Optional[asyncio.Task] = None
        self._dropped = 0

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

    def status(self) -> ProxyStatus:
        """
        Current proxy state.

        Returns:
            ProxyStatus.
        """

        return ProxyStatus(
            running     = self._server is not None and self._server.running,
            host        = self._advertise_host,
            port        = self._advertise_port,
            vault_id    = self._vault_id,
            ca_cert_url = '/api/v1/proxy/ca.pem',
            error       = self._error,
        )

    async def open(self) -> None:
        """
        Start the background flow writer.
        """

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

        if self._server is None or not self._server.running:
            server = ProxyServer(self._settings, certs=self.certs, sink=self)

            try:
                await server.start()

            except OSError as error:
                self._error = f'Cannot listen on {self._settings.host}:{self._settings.port}: {error.strerror or error}'
                await self._announce()

                raise ServiceUnavailableError(self._error) from error

            self._server = server
            self._error = None

        await self._announce()

        return self.status()

    async def stop(self) -> ProxyStatus:
        """
        Stop the listener; captured history is kept.

        Returns:
            New status.
        """

        async with self._lock:
            if self._server is not None:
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
