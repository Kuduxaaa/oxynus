"""
Files attached to findings and reports (`docs/design/file-attachments.md`).

An attachment pins the revision that was evidence and keeps what the
file was, so later edits, renames or a final delete never change what a
finding or report showed. Nothing is copied: retention never drops a
pinned revision. The file and the object must both be in the route's
vault, and a final (locked) report's files only change once it is
reopened. Agents need the object's grant on top of the files grant: read to
list, update to attach, change or detach.
"""

from typing import Dict, List, Optional, Tuple

from app.config import settings
from app.core.agents.context import require
from app.core.agents.permissions import Action, Resource
from app.core.exceptions import InvalidStateError, NotFoundError, PermissionDeniedError
from app.core.reports.kinds import ReportStatus
from app.models import FileAttachment, VaultFile
from app.repositories import FileAttachmentRepository, FindingRepository, ReportRepository
from app.schemas.files import AttachmentCreate, AttachmentRead, AttachmentUpdate
from app.services.files.access import FileAccess, actor_identity
from app.services.files.views import state_of
from app.services.notes.views import utcnow


EVENT = 'attachment.updated'

DELETED_EVENT = 'attachment.deleted'

RESOURCES = {'finding': Resource.FINDINGS, 'report': Resource.REPORTS}


class FileAttachmentService(FileAccess):
    """
    Attach files to findings and reports, list, re-pin and detach.
    """

    @property
    def attachments(self) -> FileAttachmentRepository:
        """
        Attachment repository bound to this unit of work.
        """

        return FileAttachmentRepository(self.session)

    async def unlocked(self, vault_id: int, kind: str, object_id: int) -> None:
        """
        Refuse changes to the evidence of a final (locked) report.

        Raises:
            InvalidStateError: The report is final.
        """

        if kind == 'report':
            report = await ReportRepository(self.session).get(object_id)

            if report is not None and report.vault_id == vault_id and report.status == ReportStatus.FINAL.value:
                raise InvalidStateError('This report is final; reopen it to change its files', details={'status': report.status})

    async def object_label(self, vault_id: int, kind: str, object_id: int) -> Optional[str]:
        """
        The title of a finding or report of a vault, or None when it is
        not one of the vault's.
        """

        if kind == 'finding':
            finding = await FindingRepository(self.session).get_with_target(object_id)

            return finding.title if finding is not None and finding.target is not None and finding.target.vault_id == vault_id else None

        report = await ReportRepository(self.session).get(object_id)

        return report.title if report is not None and report.vault_id == vault_id else None

    async def target(self, vault_id: int, kind: str, object_id: int) -> str:
        """
        Require a finding or report of the vault.

        Returns:
            Its title.

        Raises:
            NotFoundError: It is not one of the vault's.
        """

        label = await self.object_label(vault_id, kind, object_id)

        if label is None:
            raise NotFoundError(kind.capitalize(), object_id)

        return label

    async def reads(self, rows: List[FileAttachment], labels: Optional[Dict[Tuple[str, int], Optional[str]]] = None) -> List[AttachmentRead]:
        """
        Representations of attachments with their files' current state.
        """

        ids = sorted({row.file_id for row in rows if row.file_id is not None})
        files = {file.id: file for file in await self.files.of_ids(rows[0].vault_id, ids)} if ids else {}

        return [self.read_one(row, files.get(row.file_id), (labels or {}).get((row.object_kind, row.object_id))) for row in rows]

    @staticmethod
    def read_one(row: FileAttachment, file: Optional[VaultFile], label: Optional[str]) -> AttachmentRead:
        """
        One attachment as read.
        """

        return AttachmentRead(
            id           = row.id,
            vault_id     = row.vault_id,
            file_id      = row.file_id,
            kind         = row.object_kind,
            object_id    = row.object_id,
            object_label = label,
            revision     = row.revision,
            name         = row.name,
            size         = row.size,
            sha256       = row.sha256,
            mime         = row.mime,
            note         = row.note,
            actor        = row.actor,
            agent_id     = row.agent_id,
            created_at   = row.created_at,
            updated_at   = row.updated_at,
            file_exists  = file is not None,
            file_name    = file.name if file is not None else None,
            file_state   = state_of(file) if file is not None else None,
            changed      = file is not None and file.sha256 != row.sha256,
            app_version  = row.app_version,
        )

    async def of_object(self, vault_id: int, kind: str, object_id: int) -> List[AttachmentRead]:
        """
        Files attached to one object, newest first.

        Raises:
            PermissionDeniedError: An agent without the object's read grant.
            NotFoundError: The object is not in the vault.
        """

        require(RESOURCES[kind], Action.READ, vault_id)

        label = await self.target(vault_id, kind, object_id)
        rows = await self.attachments.of_object(vault_id, kind, object_id)

        return await self.reads(rows, {(kind, object_id): label}) if rows else []

    async def of_file(self, vault_id: int, file_id: int) -> List[AttachmentRead]:
        """
        Where a file is attached, newest first, with the objects' titles;
        attachments to objects an agent may not read are left out.
        """

        file = await self.owned(vault_id, file_id)
        rows = [row for row in await self.attachments.of_file(file.id) if self.may_read(row.object_kind, vault_id)]
        labels = {(row.object_kind, row.object_id): await self.object_label(vault_id, row.object_kind, row.object_id) for row in rows}

        return await self.reads(rows, labels) if rows else []

    @staticmethod
    def may_read(kind: str, vault_id: int) -> bool:
        """
        Whether the caller may read objects of a kind.
        """

        try:
            require(RESOURCES[kind], Action.READ, vault_id)
        except PermissionDeniedError:
            return False

        return True

    def pin(self, row: FileAttachment, file: VaultFile) -> None:
        """
        Make an attachment show the file as it is now.
        """

        row.revision = file.revision if file.note_id is None else None
        row.name = file.name
        row.size = file.size
        row.sha256 = file.sha256
        row.mime = file.mime
        row.app_version = settings.VERSION

    async def attach(self, vault_id: int, payload: AttachmentCreate) -> Tuple[AttachmentRead, bool]:
        """
        Attach a file to a finding or report, pinning its current revision;
        a file already attached there is re-pinned instead.

        Returns:
            The attachment and whether it is new.

        Raises:
            PermissionDeniedError: An agent without the object's update grant.
            NotFoundError: The file or the object is not in the vault.
            InvalidStateError: The file is in the trash.
        """

        require(RESOURCES[payload.kind], Action.UPDATE, vault_id)

        file = await self.owned(vault_id, payload.file_id)
        label = await self.target(vault_id, payload.kind, payload.object_id)

        if file.trashed_at is not None:
            raise InvalidStateError('Restore the file from the trash before attaching it', details={'reason': 'trashed'})

        await self.unlocked(vault_id, payload.kind, payload.object_id)

        actor, agent_id = actor_identity()
        now = utcnow()
        row = await self.attachments.find(file.id, payload.kind, payload.object_id)
        created = row is None

        if row is None:
            row = FileAttachment(
                vault_id    = vault_id,
                file_id     = file.id,
                object_kind = payload.kind,
                object_id   = payload.object_id,
                created_at  = now,
            )

            self.session.add(row)

        self.pin(row, file)

        if payload.note is not None:
            row.note = payload.note or None

        row.actor = actor
        row.agent_id = agent_id
        row.updated_at = now

        await self.session.flush()
        await self.commit()

        read = self.read_one(row, file, label)

        await self.announce(EVENT, {'action': 'attached' if created else 'repinned', 'attachment': read.model_dump(mode='json')}, vault_id=vault_id)

        return read, created

    async def owned_attachment(self, vault_id: int, attachment_id: int) -> FileAttachment:
        """
        An attachment of a vault.

        Raises:
            NotFoundError: It does not exist or belongs to another vault.
        """

        row = await self.attachments.get(attachment_id)

        if row is None or row.vault_id != vault_id:
            raise NotFoundError('Attachment', attachment_id)

        return row

    async def update(self, vault_id: int, attachment_id: int, payload: AttachmentUpdate) -> AttachmentRead:
        """
        Change an attachment's note, or pin the file's current revision.

        Raises:
            InvalidStateError: Re-pinning a file deleted for good.
        """

        row = await self.owned_attachment(vault_id, attachment_id)

        require(RESOURCES[row.object_kind], Action.UPDATE, vault_id)
        await self.unlocked(vault_id, row.object_kind, row.object_id)

        file = await self.files.get(row.file_id) if row.file_id is not None else None

        if payload.repin:
            if file is None:
                raise InvalidStateError('The file was deleted for good; its evidence stays as it was', details={'reason': 'file_deleted'})

            self.pin(row, file)

        if 'note' in payload.model_fields_set:
            row.note = payload.note or None

        row.updated_at = utcnow()

        await self.commit()

        read = self.read_one(row, file, await self.object_label(vault_id, row.object_kind, row.object_id))

        await self.announce(EVENT, {'action': 'repinned' if payload.repin else 'updated', 'attachment': read.model_dump(mode='json')}, vault_id=vault_id)

        return read

    async def detach(self, vault_id: int, attachment_id: int) -> None:
        """
        Remove an attachment; the file stays.
        """

        row = await self.owned_attachment(vault_id, attachment_id)

        require(RESOURCES[row.object_kind], Action.UPDATE, vault_id)
        await self.unlocked(vault_id, row.object_kind, row.object_id)

        data = {'id': row.id, 'vault_id': vault_id, 'kind': row.object_kind, 'object_id': row.object_id, 'file_id': row.file_id}

        await self.session.delete(row)
        await self.commit()
        await self.announce(DELETED_EVENT, data, vault_id=vault_id)
