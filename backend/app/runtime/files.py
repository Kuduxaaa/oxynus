"""
The vault file storage of a running workstation (`docs/files/storage.md`).

Holds the storage adapter and the installation's limits, sweeps
incomplete uploads and orphaned contents before the API serves, and
removes a vault's storage directory when the vault is deleted (its rows
go with the vault through ON DELETE CASCADE). A deletion missed while
the workstation was down is caught by the next start's sweep.
"""

import asyncio

from dataclasses import dataclass
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.core.events import EventBus
from app.core.files import LocalStorage, SweepReport, sweep
from app.models import Vault
from app.repositories import FileRevisionRepository
from app.utils.logger import logger


@dataclass(frozen=True)
class FileLimits:
    """
    Installation limits of vault files.

    Attributes:
        max_file_bytes: Largest content one upload or save may store.
        vault_quota: Bytes of contents one vault may keep.
        revisions_kept: Newest revisions kept per file.
        revision_bytes: Bytes the revisions of one file may keep.
    """

    max_file_bytes: int
    vault_quota:    int
    revisions_kept: int
    revision_bytes: int

    @classmethod
    def from_settings(cls, settings: Settings) -> 'FileLimits':
        """
        The limits configured for this installation.
        """

        return cls(
            max_file_bytes = settings.FILES_MAX_BYTES,
            vault_quota    = settings.FILES_VAULT_QUOTA,
            revisions_kept = settings.FILES_REVISIONS_KEPT,
            revision_bytes = settings.FILES_REVISION_BYTES,
        )


class FilesRuntime:
    """
    Storage, limits and housekeeping of vault files.

    Attributes:
        storage: The managed local storage.
        limits: Installation limits.
    """

    def __init__(self, settings: Settings, session_factory: async_sessionmaker[AsyncSession], bus: EventBus):
        self.storage = LocalStorage(settings.FILES_DIR)
        self.limits = FileLimits.from_settings(settings)
        self.session_factory = session_factory
        self.bus = bus
        self.task: Optional[asyncio.Task] = None

    async def start(self) -> SweepReport:
        """
        Sweep the storage, then follow vault deletions.

        Returns:
            What the sweep removed.
        """

        async with self.session_factory() as session:
            vault_ids = set((await session.execute(select(Vault.id))).scalars().all())
            referenced = await FileRevisionRepository(session).every_ref()

        report = await asyncio.to_thread(sweep, self.storage, vault_ids, referenced)

        if report.tmp or report.vaults or report.objects:
            logger.info('File storage sweep removed %d incomplete uploads, %d vault directories, %d orphaned contents', report.tmp, report.vaults, report.objects)

        self.task = asyncio.get_running_loop().create_task(self.follow_deletions())

        return report

    @property
    def following(self) -> bool:
        """
        Whether vault deletions are being followed.
        """

        return self.task is not None and not self.task.done()

    async def follow_deletions(self) -> None:
        """
        Remove the storage directory of every deleted vault.
        """

        subscription = self.bus.subscribe()

        try:
            async for event in subscription:
                if event.type == 'vault.deleted' and isinstance(event.data.get('id'), int):
                    await asyncio.to_thread(self.storage.remove_vault, event.data['id'])

        finally:
            self.bus.unsubscribe(subscription)

    async def stop(self) -> None:
        """
        Stop following vault deletions.
        """

        if self.task is not None:
            self.task.cancel()

            try:
                await self.task

            except (asyncio.CancelledError, Exception):
                pass

            self.task = None
