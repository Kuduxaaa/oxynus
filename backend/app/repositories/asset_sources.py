"""
Reads of the research data the inventory is built from, and the
per-vault sync state.

Flows are read past a watermark, in id order, as summary columns and
response headers only: never request or response bodies. Targets, scans
and findings are small and are read whole on every sync.
"""

from typing import Any, List, Optional

from sqlalchemy import func, select

from app.models import AssetSyncState, Finding, ProxyFlow, Scan, Target
from app.repositories.base import BaseRepository


FLOW_COLUMNS = (
    ProxyFlow.id,
    ProxyFlow.method,
    ProxyFlow.scheme,
    ProxyFlow.host,
    ProxyFlow.port,
    ProxyFlow.path,
    ProxyFlow.query,
    ProxyFlow.status_code,
    ProxyFlow.mime_type,
    ProxyFlow.kind,
    ProxyFlow.response_headers,
    ProxyFlow.created_at,
)


class AssetSourceRepository(BaseRepository[AssetSyncState]):
    """
    Source reads and sync state of the inventory.
    """

    model = AssetSyncState

    async def state(self, vault_id: int) -> AssetSyncState:
        """
        The vault's sync state, created on first use.
        """

        rows = await self.all(select(AssetSyncState).where(AssetSyncState.vault_id == vault_id))

        if rows:
            return rows[0]

        return await self.add(AssetSyncState(vault_id=vault_id, flow_watermark=0, stats={}))

    async def peek_state(self, vault_id: int) -> Optional[AssetSyncState]:
        """
        The vault's sync state, or None before the first sync.
        """

        rows = await self.all(select(AssetSyncState).where(AssetSyncState.vault_id == vault_id))

        return rows[0] if rows else None

    async def flows_after(self, vault_id: int, watermark: int, limit: int) -> List[Any]:
        """
        The next flows past a watermark, in id order.
        """

        result = await self.session.execute(
            select(*FLOW_COLUMNS).where(ProxyFlow.vault_id == vault_id, ProxyFlow.id > watermark).order_by(ProxyFlow.id).limit(limit)
        )

        return list(result.all())

    async def pending_flows(self, vault_id: int, watermark: int) -> int:
        """
        Flows past the watermark that a sync has not read yet.
        """

        result = await self.session.execute(
            select(func.count()).select_from(ProxyFlow).where(ProxyFlow.vault_id == vault_id, ProxyFlow.id > watermark)
        )

        return int(result.scalar_one())

    async def targets(self, vault_id: int) -> List[Any]:
        """
        (id, identifier, ip_address, tech_stack, created_at) of a vault's
        targets.
        """

        result = await self.session.execute(
            select(Target.id, Target.identifier, Target.ip_address, Target.tech_stack, Target.created_at)
            .where(Target.vault_id == vault_id).order_by(Target.id)
        )

        return list(result.all())

    async def scans(self, vault_id: int) -> List[Any]:
        """
        (id, target_id, config, created_at) of a vault's scans.
        """

        result = await self.session.execute(
            select(Scan.id, Scan.target_id, Scan.config, Scan.created_at)
            .join(Target, Scan.target_id == Target.id).where(Target.vault_id == vault_id).order_by(Scan.id)
        )

        return list(result.all())

    async def findings(self, vault_id: int) -> List[Any]:
        """
        (id, affected_url, signature_id, created_at, identifier) of a
        vault's findings with their target's identifier.
        """

        result = await self.session.execute(
            select(Finding.id, Finding.affected_url, Finding.signature_id, Finding.created_at, Target.identifier)
            .join(Target, Finding.target_id == Target.id).where(Target.vault_id == vault_id).order_by(Finding.id)
        )

        return list(result.all())

    async def finding_labels(self, vault_id: int, ids: List[int]) -> dict:
        """
        {id: (title, severity, status)} of findings of a vault.
        """

        if not ids:
            return {}

        result = await self.session.execute(
            select(Finding.id, Finding.title, Finding.severity, Finding.status)
            .join(Target, Finding.target_id == Target.id).where(Target.vault_id == vault_id, Finding.id.in_(sorted(set(ids))))
        )

        return {int(row.id): (row.title, getattr(row.severity, 'value', row.severity), getattr(row.status, 'value', row.status)) for row in result.all()}

    async def target_labels(self, vault_id: int, ids: List[int]) -> dict:
        """
        {id: identifier} of targets of a vault.
        """

        if not ids:
            return {}

        result = await self.session.execute(select(Target.id, Target.identifier).where(Target.vault_id == vault_id, Target.id.in_(sorted(set(ids)))))

        return {int(row.id): row.identifier for row in result.all()}

    async def existing_flows(self, vault_id: int, ids: List[int]) -> set:
        """
        The ids among `ids` that are flows of the vault.
        """

        if not ids:
            return set()

        result = await self.session.execute(select(ProxyFlow.id).where(ProxyFlow.vault_id == vault_id, ProxyFlow.id.in_(sorted(set(ids)))))

        return {int(value) for value in result.scalars().all()}
