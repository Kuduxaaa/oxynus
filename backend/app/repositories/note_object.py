"""
Labels of the research objects notes reference.

A reference is a kind and an id that SQL cannot check, so reads ask, per
kind, which of the ids are objects of the note's vault and what they are
called now. One query per kind, never one per reference. Payload
collections of the global library count as part of every vault.
"""

from typing import Any, Dict, Iterable, List, Tuple

from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.notes.links import LinkKind
from app.models import Attack, Comparison, Finding, Note, PayloadCollection, ProxyFlow, RepeaterTab, ResearchAsset, Scan, Target, VaultFile


LABEL_CHARS = 200


def flow_label(method: str, host: str, path: str) -> str:
    """
    A request as `METHOD host/path`; the query string is left out.
    """

    return f'{method} {host}{path}'


def label_query(kind: LinkKind, vault_id: int) -> Tuple[Select, Any]:
    """
    A select of (id, label parts...) for one kind in a vault, and the id
    column to filter on.
    """

    if kind == LinkKind.FLOW:
        return select(ProxyFlow.id, ProxyFlow.method, ProxyFlow.host, ProxyFlow.path).where(ProxyFlow.vault_id == vault_id), ProxyFlow.id

    if kind == LinkKind.TARGET:
        return select(Target.id, Target.identifier).where(Target.vault_id == vault_id), Target.id

    if kind == LinkKind.FINDING:
        query = select(Finding.id, Finding.title).join(Target, Finding.target_id == Target.id).where(Target.vault_id == vault_id)

        return query, Finding.id

    if kind == LinkKind.SCAN:
        query = select(Scan.id, Scan.scan_type, Target.identifier).join(Target, Scan.target_id == Target.id).where(Target.vault_id == vault_id)

        return query, Scan.id

    if kind == LinkKind.ASSET:
        return select(ResearchAsset.id, ResearchAsset.value).where(ResearchAsset.vault_id == vault_id), ResearchAsset.id

    if kind == LinkKind.NOTE:
        return select(Note.id, Note.title).where(Note.vault_id == vault_id), Note.id

    if kind == LinkKind.PAYLOADS:
        query = select(PayloadCollection.id, PayloadCollection.name).where(
            or_(PayloadCollection.vault_id == vault_id, PayloadCollection.vault_id.is_(None))
        )

        return query, PayloadCollection.id

    if kind == LinkKind.ATTACK:
        return select(Attack.id, Attack.name).where(Attack.vault_id == vault_id), Attack.id

    if kind == LinkKind.COMPARISON:
        return select(Comparison.id, Comparison.title).where(Comparison.vault_id == vault_id), Comparison.id

    if kind == LinkKind.FILE:
        return select(VaultFile.id, VaultFile.name).where(VaultFile.vault_id == vault_id), VaultFile.id

    return select(RepeaterTab.id, RepeaterTab.name).where(RepeaterTab.vault_id == vault_id), RepeaterTab.id


def label_of(kind: LinkKind, object_id: int, parts: Tuple[Any, ...]) -> str:
    """
    The label of one object from the columns its query selected.
    """

    if kind == LinkKind.FLOW:
        return flow_label(*parts)

    if kind == LinkKind.SCAN:
        scan_type, identifier = parts
        name = getattr(scan_type, 'value', scan_type)

        return f'{name} scan of {identifier}'

    if kind == LinkKind.REPEATER:
        return parts[0] or f'Repeater tab {object_id}'

    if kind == LinkKind.COMPARISON:
        return parts[0] or 'Working comparison'

    return str(parts[0])


class NoteObjectRepository:
    """
    Current labels of referenced objects.

    Attributes:
        session: Database session of the current unit of work.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def labels(self, vault_id: int, kind: LinkKind, ids: Iterable[int]) -> Dict[int, str]:
        """
        Labels of the ids that are objects of a vault.

        Args:
            vault_id: The note's vault.
            kind: Object kind.
            ids: Referenced ids.

        Returns:
            Label by id; ids that are not objects of the vault are left
            out.
        """

        candidates = sorted(set(ids))

        if not candidates:
            return {}

        query, column = label_query(kind, vault_id)
        result = await self.session.execute(query.where(column.in_(candidates)))

        return {int(row[0]): label_of(kind, int(row[0]), tuple(row[1:]))[:LABEL_CHARS] for row in result.all()}

    async def file_notes(self, vault_id: int, file_ids: Iterable[int]) -> Dict[int, int]:
        """
        The notes behind note-backed files of a vault.

        Args:
            vault_id: The vault.
            file_ids: Referenced file ids.

        Returns:
            Note id by file id, for the files that are notes.
        """

        candidates = sorted(set(file_ids))

        if not candidates:
            return {}

        result = await self.session.execute(
            select(VaultFile.id, VaultFile.note_id)
            .where(VaultFile.vault_id == vault_id, VaultFile.id.in_(candidates), VaultFile.note_id.is_not(None))
        )

        return {int(file_id): int(note_id) for file_id, note_id in result.all()}

    async def note_files(self, vault_id: int, note_id: int) -> List[int]:
        """
        Ids of the files a note of a vault backs.
        """

        result = await self.session.execute(
            select(VaultFile.id).where(VaultFile.vault_id == vault_id, VaultFile.note_id == note_id)
        )

        return [int(file_id) for file_id in result.scalars().all()]
