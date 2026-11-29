"""
Vault file queries: filtered pages, name checks, the files that follow a
note, notes without a file, folder moves and storage totals.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from sqlalchemy import func, or_, select, update

from app.models import FileRevision, Note, VaultFile
from app.repositories.base import BaseRepository
from app.repositories.file_query import FileFilter, filter_conditions, ordering


class VaultFileRepository(BaseRepository[VaultFile]):
    """
    Data access for vault files.
    """

    model = VaultFile

    async def search(self, vault_id: int, criteria: FileFilter) -> Tuple[List[VaultFile], int]:
        """
        One page of files and the number of matches.
        """

        conditions = filter_conditions(vault_id, criteria)
        total = await self.count(*conditions)
        rows = await self.list(*conditions, order_by=ordering(criteria), offset=criteria.offset, limit=criteria.limit)

        return rows, total

    async def count_for_vault(self, vault_id: int) -> int:
        """
        Files of a vault, trashed ones included.
        """

        return await self.count(VaultFile.vault_id == vault_id)

    async def keys_in(self, vault_id: int, folder_id: Optional[int], exclude_id: Optional[int] = None) -> Set[str]:
        """
        Name keys of the files outside the trash in one folder.
        """

        query = select(VaultFile.name_key).where(
            VaultFile.vault_id == vault_id,
            VaultFile.trashed_at.is_(None),
            VaultFile.folder_id.is_(None) if folder_id is None else VaultFile.folder_id == folder_id,
        )

        if exclude_id is not None:
            query = query.where(VaultFile.id != exclude_id)

        result = await self.session.execute(query)

        return set(result.scalars().all())

    async def for_note(self, note_id: int) -> List[VaultFile]:
        """
        The files a note backs.
        """

        return await self.list(VaultFile.note_id == note_id)

    async def follow_note(self, note: Note, sha256: str, actor: str, agent_id: Optional[int], now: datetime) -> List[Dict[str, Any]]:
        """
        Bring the files a note backs in step with it: size, checksum,
        folder and archive state. Restoring an archived note takes its
        file out of the trash too. Rows already in step are left alone,
        so calling this twice changes nothing more.

        Returns:
            {id, vault_id, note_id, version} of every changed file.
        """

        values: Dict[str, Any] = {
            'size':        note.size,
            'sha256':      sha256,
            'folder_id':   note.folder_id,
            'archived_at': note.archived_at,
            'actor':       actor,
            'agent_id':    agent_id,
            'version':     VaultFile.version + 1,
            'updated_at':  now,
        }

        differs = [
            VaultFile.sha256 != sha256,
            VaultFile.folder_id.is_distinct_from(note.folder_id),
            VaultFile.archived_at.is_(None) if note.archived_at is not None else VaultFile.archived_at.is_not(None),
        ]

        if note.archived_at is None:
            values['trashed_at'] = None
            differs.append(VaultFile.trashed_at.is_not(None))

        result = await self.session.execute(
            update(VaultFile)
            .where(VaultFile.note_id == note.id, or_(*differs))
            .values(**values)
            .returning(VaultFile.id, VaultFile.vault_id, VaultFile.version)
            .execution_options(synchronize_session=False)
        )

        return [{'id': row[0], 'vault_id': row[1], 'note_id': note.id, 'version': row[2]} for row in result.all()]

    async def move_out_of(self, folder_id: int, parent_id: Optional[int], now: datetime) -> None:
        """
        Move every file of a folder to another folder (None: top level).
        """

        await self.session.execute(
            update(VaultFile)
            .where(VaultFile.folder_id == folder_id)
            .values(folder_id=parent_id, updated_at=now)
            .execution_options(synchronize_session=False)
        )

    async def trashed(self, vault_id: int) -> List[VaultFile]:
        """
        Files in a vault's trash.
        """

        return await self.list(VaultFile.vault_id == vault_id, VaultFile.trashed_at.is_not(None), order_by=(VaultFile.id,))

    async def largest(self, vault_id: int, limit: int) -> List[VaultFile]:
        """
        A vault's largest files outside the trash.
        """

        return await self.list(
            VaultFile.vault_id == vault_id,
            VaultFile.trashed_at.is_(None),
            order_by = (VaultFile.size.desc(), VaultFile.id),
            limit    = limit,
        )

    async def totals(self, vault_id: int) -> Dict[str, int]:
        """
        Counts and current sizes per state, plus note-backed and
        quarantined counts.
        """

        archived = VaultFile.archived_at.is_not(None) & VaultFile.trashed_at.is_(None)
        trashed = VaultFile.trashed_at.is_not(None)

        result = await self.session.execute(
            select(
                func.count(),
                func.coalesce(func.sum(VaultFile.size), 0),
                func.count().filter(archived),
                func.coalesce(func.sum(VaultFile.size).filter(archived), 0),
                func.count().filter(trashed),
                func.coalesce(func.sum(VaultFile.size).filter(trashed), 0),
                func.count().filter(VaultFile.note_id.is_not(None)),
                func.count().filter(VaultFile.quarantined.is_(True)),
            ).where(VaultFile.vault_id == vault_id)
        )

        row = result.one()
        keys = ('files', 'bytes', 'archived', 'archived_bytes', 'trashed', 'trashed_bytes', 'note_backed', 'quarantined')

        return {key: int(value or 0) for key, value in zip(keys, row)}

    async def stored_bytes(self, vault_id: int) -> int:
        """
        Bytes a vault's contents take in storage: each distinct content
        once, whatever number of revisions and copies reference it.
        """

        distinct = (
            select(FileRevision.storage_ref, func.max(FileRevision.size).label('size'))
            .where(FileRevision.vault_id == vault_id)
            .group_by(FileRevision.storage_ref)
            .subquery()
        )

        result = await self.session.execute(select(func.coalesce(func.sum(distinct.c.size), 0)))

        return int(result.scalar_one())

    async def of_ids(self, vault_id: int, ids: Sequence[int]) -> List[VaultFile]:
        """
        Files of a vault by id; ids of other vaults are left out.
        """

        if not ids:
            return []

        return await self.list(VaultFile.vault_id == vault_id, VaultFile.id.in_(sorted(set(ids))), order_by=(VaultFile.id,))

    async def unbacked_notes(self, after_id: int, limit: int) -> List[Note]:
        """
        Notes that back no file yet, by id after a cursor.

        Args:
            after_id: Only notes with a greater id.
            limit: Most notes returned.
        """

        result = await self.session.execute(
            select(Note)
            .outerjoin(VaultFile, VaultFile.note_id == Note.id)
            .where(VaultFile.id.is_(None), Note.id > after_id)
            .order_by(Note.id)
            .limit(limit)
        )

        return list(result.scalars().all())
