"""
Finding use cases: manual recording, triage and engine-produced findings.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.exceptions import NotFoundError
from app.models import AnnotationKind, Finding, FindingStatus, Severity
from app.repositories import AnnotationRepository, FileAttachmentRepository, FindingFilter, FindingRepository
from app.schemas.finding import FindingCreate, FindingRead, FindingUpdate
from app.services.base import BaseService
from app.services.target_service import TargetService


class FindingService(BaseService):
    """
    Record and triage findings.
    """

    @property
    def findings(self) -> FindingRepository:
        """
        Finding repository bound to this unit of work.
        """

        return FindingRepository(self.session)

    @staticmethod
    def serialize(finding: Finding) -> FindingRead:
        """
        Serialise a finding whose target is loaded.

        Args:
            finding: Finding entity.

        Returns:
            API representation.
        """

        identifier = finding.target.identifier if finding.target is not None else None

        return FindingRead.model_validate(finding).model_copy(update={'target_identifier': identifier})

    async def get(self, vault_id: int, finding_id: int) -> Finding:
        """
        Fetch a finding that belongs to a vault.

        Args:
            vault_id: Owning vault.
            finding_id: Finding primary key.

        Returns:
            The finding with its target loaded.

        Raises:
            NotFoundError: If the finding does not exist in this vault.
        """

        finding = await self.findings.get_with_target(finding_id)

        if finding is None or finding.target.vault_id != vault_id:
            raise NotFoundError('Finding', finding_id)

        return finding

    async def list(self, vault_id: int, criteria: FindingFilter) -> List[FindingRead]:
        """
        List the findings of a vault.

        Args:
            vault_id: Owning vault.
            criteria: Filters.

        Returns:
            Findings, most severe first.
        """

        return [self.serialize(f) for f in await self.findings.list_for_vault(vault_id, criteria)]

    async def create(self, vault_id: int, payload: FindingCreate) -> FindingRead:
        """
        Record a finding manually.

        Args:
            vault_id: Owning vault.
            payload: Validated input.

        Returns:
            The created finding.
        """

        await TargetService(self.session, self.bus).get(vault_id, payload.target_id)

        finding = await self.findings.create(payload.model_dump())
        await self.commit()

        return await self._announce_created(vault_id, finding.id)

    async def update(self, vault_id: int, finding_id: int, payload: FindingUpdate) -> FindingRead:
        """
        Triage or edit a finding.

        Args:
            vault_id: Owning vault.
            finding_id: Finding primary key.
            payload: Fields to change.

        Returns:
            The updated finding.
        """

        finding = await self.get(vault_id, finding_id)
        changes = payload.model_dump(exclude_unset=True)

        if changes.get('status') == FindingStatus.REPORTED and finding.reported_at is None:
            changes['reported_at'] = datetime.now(timezone.utc)

        await self.findings.update(finding, changes)
        await self.commit()

        result = self.serialize(await self.get(vault_id, finding_id))
        await self.announce('finding.updated', result.model_dump(mode='json'), vault_id=vault_id)

        return result

    async def delete(self, vault_id: int, finding_id: int) -> None:
        """
        Delete a finding with its annotation and file attachments, in one
        transaction.

        Args:
            vault_id: Owning vault.
            finding_id: Finding primary key.
        """

        finding = await self.get(vault_id, finding_id)

        await AnnotationRepository(self.session).forget(AnnotationKind.FINDING, [finding.id])
        await FileAttachmentRepository(self.session).drop_objects(vault_id, 'finding', [finding.id])
        await self.findings.delete(finding)
        await self.commit()

        await self.announce('finding.deleted', {'id': finding_id}, vault_id=vault_id)

    async def record_from_engine(
        self,
        vault_id:     int,
        target_id:    int,
        scan_id:      int,
        signature_id: Optional[int],
        values:       Dict[str, Any],
    ) -> Optional[FindingRead]:
        """
        Persist a finding produced by a scan engine, skipping duplicates.

        Args:
            vault_id: Owning vault.
            target_id: Scanned target.
            scan_id: Producing scan.
            signature_id: Signature primary key, if a signature matched.
            values: Finding fields (title, severity, affected_url, evidence...).

        Returns:
            The new finding, or None if an equivalent one already exists.
        """

        duplicate = await self.findings.find_duplicate(
            target_id    = target_id,
            signature_id = signature_id,
            title        = values['title'],
            affected_url = values.get('affected_url'),
        )

        if duplicate is not None:
            return None

        finding = await self.findings.create({
            **values,
            'target_id':    target_id,
            'scan_id':      scan_id,
            'signature_id': signature_id,
            'severity':     Severity(values.get('severity', Severity.INFO)),
            'status':       FindingStatus.NEW,
        })

        await self.commit()

        return await self._announce_created(vault_id, finding.id)

    async def _announce_created(self, vault_id: int, finding_id: int) -> FindingRead:
        """
        Reload a new finding, publish it and return its representation.

        Args:
            vault_id: Owning vault.
            finding_id: New finding id.

        Returns:
            API representation of the finding.
        """

        result = self.serialize(await self.get(vault_id, finding_id))
        await self.announce('finding.created', result.model_dump(mode='json'), vault_id=vault_id)

        return result
