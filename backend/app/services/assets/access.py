"""
Shared lookups, cursors and events of the asset services.

Everything is vault-scoped: an asset of another vault is reported
exactly like one that does not exist.
"""

import base64
import json

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.assets.types import Actor
from app.core.events import EventBus
from app.core.exceptions import InvalidValueError, NotFoundError
from app.core.redaction import in_agent_call
from app.models import ResearchAsset, Vault
from app.repositories import (
    AnnotationMarkRepository,
    AssetEventRepository,
    AssetObservationRepository,
    AssetRelationRepository,
    AssetRepository,
    AssetSourceRepository,
)
from app.services.base import BaseService
from app.services.vault_service import VaultService


UPDATED_EVENT = 'asset.updated'

DELETED_EVENT = 'asset.deleted'

SYNCED_EVENT = 'assets.synced'

EVENT_IDS = 100
"""
Asset ids named in one `asset.updated` event; `count` always has the
full number.
"""


def current_actor() -> Actor:
    """
    Who is making the change: an agent inside an MCP call, else the user.
    """

    return Actor.AGENT if in_agent_call() else Actor.USER


def utc(value: Optional[datetime]) -> datetime:
    """
    A stored time as an aware UTC datetime (SQLite drops the zone); now
    when there is none.
    """

    if value is None:
        return datetime.now(timezone.utc)

    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def encode_cursor(value: Any, last_id: int) -> str:
    """
    An opaque cursor of a (sort value, id) pair.
    """

    if isinstance(value, datetime):
        value = {'t': utc(value).isoformat()}

    return base64.urlsafe_b64encode(json.dumps([value, last_id]).encode('utf-8')).decode('ascii')


def decode_cursor(cursor: Optional[str]) -> Optional[Tuple[Any, int]]:
    """
    The (sort value, id) pair of a cursor, or None.

    Raises:
        InvalidValueError: The cursor was not made by this API.
    """

    if not cursor:
        return None

    try:
        value, last_id = json.loads(base64.urlsafe_b64decode(cursor.encode('ascii')))

        if isinstance(value, dict):
            value = datetime.fromisoformat(value['t'])

        return value, int(last_id)

    except (ValueError, TypeError, KeyError) as error:
        raise InvalidValueError('Invalid cursor', details={'field': 'cursor'}) from error


class AssetAccess(BaseService):
    """
    Base of the asset services: repositories, ownership and events.

    Attributes:
        assets: Asset repository.
        observations: Observation repository.
        relations: Relation repository.
        events: History repository.
        sources: Source reads and sync state.
        marks: Annotation marks of assets.
        vaults: Vault service.
    """

    def __init__(self, session: AsyncSession, bus: EventBus):
        super().__init__(session, bus)

        self.assets = AssetRepository(session)
        self.observations = AssetObservationRepository(session)
        self.relations = AssetRelationRepository(session)
        self.events = AssetEventRepository(session)
        self.sources = AssetSourceRepository(session)
        self.marks = AnnotationMarkRepository(session)
        self.vaults = VaultService(session, bus)

    async def vault(self, vault_id: int) -> Vault:
        """
        The vault of the route or tool call.

        Raises:
            NotFoundError: The vault does not exist.
        """

        return await self.vaults.get(vault_id)

    async def owned(self, vault_id: int, asset_id: int) -> ResearchAsset:
        """
        An asset of a vault.

        Raises:
            NotFoundError: It does not exist or belongs to another vault.
        """

        asset = await self.assets.get(asset_id)

        if asset is None or asset.vault_id != vault_id:
            raise NotFoundError('Asset', asset_id)

        return asset

    async def changed(self, vault_id: int, action: str, ids: List[int]) -> None:
        """
        Announce created or changed assets (ids and counts only).
        """

        if not ids:
            return

        data: Dict[str, Any] = {'action': action, 'vault_id': vault_id, 'count': len(ids), 'ids': ids[:EVENT_IDS]}

        await self.announce(UPDATED_EVENT, data, vault_id=vault_id)

    async def deleted(self, vault_id: int, asset_id: int) -> None:
        """
        Announce a deleted asset.
        """

        await self.announce(DELETED_EVENT, {'id': asset_id, 'vault_id': vault_id}, vault_id=vault_id)
