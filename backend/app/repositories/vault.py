"""
Vault queries.
"""

from typing import Dict, List

from sqlalchemy import func, select

from app.models import Finding, Scan, Target, Vault
from app.models.scan import ACTIVE_STATUSES
from app.repositories.base import BaseRepository


class VaultRepository(BaseRepository[Vault]):
    """
    Data access for vaults.
    """

    model = Vault

    async def list_ordered(self) -> List[Vault]:
        """
        List all vaults alphabetically.

        Returns:
            Vaults ordered by name.
        """

        return await self.list(order_by=(func.lower(Vault.name),))

    async def statistics(self, vault_id: int) -> Dict[str, object]:
        """
        Aggregate counters for one vault.

        Args:
            vault_id: Vault primary key.

        Returns:
            Target count, finding counts per severity, active scan count and
            the timestamp of the most recent activity.
        """

        targets = await self.session.execute(
            select(func.count(Target.id)).where(Target.vault_id == vault_id)
        )

        severity_rows = await self.session.execute(
            select(Finding.severity, func.count(Finding.id))
            .join(Target, Finding.target_id == Target.id)
            .where(Target.vault_id == vault_id)
            .group_by(Finding.severity)
        )

        active_scans = await self.session.execute(
            select(func.count(Scan.id))
            .join(Target, Scan.target_id == Target.id)
            .where(Target.vault_id == vault_id, Scan.status.in_(ACTIVE_STATUSES))
        )

        last_finding = await self.session.execute(
            select(func.max(Finding.created_at))
            .join(Target, Finding.target_id == Target.id)
            .where(Target.vault_id == vault_id)
        )

        last_scan = await self.session.execute(
            select(func.max(Scan.created_at))
            .join(Target, Scan.target_id == Target.id)
            .where(Target.vault_id == vault_id)
        )

        by_severity = {severity.value: count for severity, count in severity_rows.all()}
        activity = [moment for moment in (last_finding.scalar(), last_scan.scalar()) if moment]

        return {
            'targets':       int(targets.scalar_one()),
            'findings':      sum(by_severity.values()),
            'by_severity':   by_severity,
            'active_scans':  int(active_scans.scalar_one()),
            'last_activity': max(activity) if activity else None,
        }
