"""
Deleting chosen flows from a vault's history.

One transaction removes the flows, their annotations, their WebSocket
summaries and frames (cascade) and the source reference of attacks built
from them, then one `proxy.flows.deleted {vault_id, ids}` event is
announced when something was deleted.

Flows carry no record of who created them, so an agent cannot be limited
to its own replays or imports: deleting chosen flows is refused inside an
MCP call, like a real prune (`docs/guides/proxy/capture.md`). The user deletes in the
interface or over REST.
"""

from typing import List, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import EventBus
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.redaction.channel import in_agent_call
from app.repositories import FlowDeleteRepository
from app.schemas.proxy import FlowDeleteResult
from app.services.base import BaseService
from app.services.vault_service import VaultService


DELETED_EVENT = 'proxy.flows.deleted'


class FlowDeleteService(BaseService):
    """
    Delete one flow or a batch of flows of a vault.
    """

    def __init__(self, session: AsyncSession, bus: EventBus):
        super().__init__(session, bus)

        self.vaults = VaultService(session, bus)
        self.flows = FlowDeleteRepository(session)

    async def delete_one(self, vault_id: int, flow_id: int) -> FlowDeleteResult:
        """
        Delete one flow of a vault.

        Args:
            vault_id: Owning vault.
            flow_id: Flow to delete.

        Returns:
            The deleted id.

        Raises:
            NotFoundError: The vault does not exist or the flow is not in it.
            PermissionDeniedError: Asked inside an MCP call.
        """

        result = await self.delete(vault_id, [flow_id])

        if not result.deleted:
            raise NotFoundError('Flow', flow_id)

        return result

    async def delete(self, vault_id: int, ids: Sequence[int]) -> FlowDeleteResult:
        """
        Delete the flows among `ids` that belong to the vault; other ids
        are ignored.

        Args:
            vault_id: Owning vault.
            ids: Requested flow ids.

        Returns:
            Number and ids of the deleted flows.

        Raises:
            NotFoundError: The vault does not exist.
            PermissionDeniedError: Asked inside an MCP call.
        """

        if in_agent_call():
            raise PermissionDeniedError(
                'Deleting flows from history can only be done by the user, in the interface or over REST',
                details = {'flow_ids': list(ids)[:20]},
            )

        await self.vaults.get(vault_id)

        owned: List[int] = await self.flows.owned(vault_id, ids)
        deleted = await self.flows.delete(vault_id, owned)

        await self.commit()

        if deleted:
            await self.announce(DELETED_EVENT, {'vault_id': vault_id, 'ids': owned}, vault_id=vault_id)

        return FlowDeleteResult(deleted=deleted, ids=owned)
