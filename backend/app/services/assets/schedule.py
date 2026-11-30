"""
Scheduled asset inventory sync (`docs/guides/assets.md`, "Scheduled
sync"): every `ASSET_SYNC_MINUTES` (0 turns it off) each vault's
inventory reads what is new in its recorded research, exactly as Sync
does. It is passive: it reads the vault's own history, scans and
findings and sends nothing to any target. A vault whose sync fails is
logged and tried again next time. Newly observed assets raise one
notification per vault (`docs/guides/notifications.md`).
"""

import asyncio

from typing import Any

from sqlalchemy import select

from app.models import Vault
from app.services.assets.sync_service import AssetSyncService
from app.services.notifications import notify
from app.utils.logger import logger


async def sync_all(session_factory: Any, bus: Any) -> int:
    """
    Sync every vault's inventory once; how many vaults were synced.
    """

    async with session_factory() as session:
        ids = (await session.execute(select(Vault.id).order_by(Vault.id))).scalars().all()

    synced = 0

    for vault_id in ids:
        try:
            async with session_factory() as session:
                result = await AssetSyncService(session, bus).sync(vault_id)

                if result.created:
                    await notify(session, bus, vault_id, 'new_assets', f'{result.created} new asset{"s" if result.created != 1 else ""} observed', 'Found by the scheduled sync of recorded research; review them in Assets.', '/assets?review=discovered', f'assets:{vault_id}')

            synced += 1
        except Exception:
            logger.exception('Scheduled asset sync of vault %s failed', vault_id)

    return synced


async def follow_asset_sync(session_factory: Any, bus: Any, settings: Any) -> None:
    """
    Sync every vault's inventory on the configured interval.
    """

    while True:
        minutes = int(getattr(settings, 'ASSET_SYNC_MINUTES', 0) or 0)

        await asyncio.sleep(max(minutes, 1) * 60)

        if minutes > 0:
            await sync_all(session_factory, bus)
