"""
References between notes and research objects: resolving them, the
notes that reference an object (backlinks) and the vault's reference
graph.
"""

from typing import Dict, Iterable, List, Optional, Tuple

from app.core.notes.limits import MAX_BACKLINKS, MAX_GRAPH_EDGES
from app.core.notes.links import LinkKind, find_links
from app.schemas.notes import Backlinks, GraphEdge, GraphNode, NoteGraph, NoteLinkRead
from app.services.notes.access import NoteAccess


Labels = Dict[Tuple[LinkKind, int], Optional[str]]


def key(kind: LinkKind, object_id: int) -> str:
    """
    The graph key of an object, `<kind>:<id>`.
    """

    return f'{kind.value}:{object_id}'


def node(kind: LinkKind, object_id: int, label: Optional[str]) -> GraphNode:
    """
    A graph node; a None label marks a missing object.
    """

    return GraphNode(
        key    = key(kind, object_id),
        kind   = kind,
        id     = object_id,
        label  = label if label is not None else f'{kind.value} {object_id}',
        exists = label is not None,
    )


class NoteLinkService(NoteAccess):
    """
    Resolve references and walk them backwards.
    """

    async def labels(self, vault_id: int, pairs: Iterable[Tuple[LinkKind, int]]) -> Labels:
        """
        Current labels of referenced objects, one query per kind.

        Args:
            vault_id: The notes' vault.
            pairs: (kind, id) pairs.

        Returns:
            Label by pair; None for an object that is not in the vault.
        """

        wanted: Dict[LinkKind, List[int]] = {}

        for kind, object_id in pairs:
            wanted.setdefault(kind, []).append(object_id)

        labels: Labels = {}

        for kind, ids in wanted.items():
            found = await self.objects.labels(vault_id, kind, ids)

            for object_id in ids:
                labels[(kind, object_id)] = found.get(object_id)

        return labels

    async def resolve(self, vault_id: int, body: str) -> List[NoteLinkRead]:
        """
        The references of a body, in first-mention order, resolved now.

        A missing object (deleted, or never in this vault) reads
        `exists: false` with the alias or `<kind> <id>` as its label.
        """

        aliases: Dict[Tuple[LinkKind, int], Optional[str]] = {}

        for match in find_links(body):
            pair = (match.kind, match.object_id)
            aliases[pair] = aliases.get(pair) or match.alias

        labels = await self.labels(vault_id, aliases)

        return [
            self.link(kind, object_id, labels.get((kind, object_id)), alias)
            for (kind, object_id), alias in aliases.items()
        ]

    @staticmethod
    def link(kind: LinkKind, object_id: int, label: Optional[str], alias: Optional[str] = None) -> NoteLinkRead:
        """
        One resolved reference.
        """

        return NoteLinkRead(
            kind   = kind,
            id     = object_id,
            label  = label if label is not None else (alias or f'{kind.value} {object_id}'),
            exists = label is not None,
            alias  = alias,
        )

    async def backlinks(self, vault_id: int, kind: LinkKind, object_id: int) -> Backlinks:
        """
        The notes of a vault that reference one object, most recently
        changed first, archived ones included. The object need not exist
        any more.

        Raises:
            NotFoundError: The vault does not exist.
        """

        await self.vault(vault_id)

        labels = await self.labels(vault_id, [(kind, object_id)])
        ids = await self.links.backlinks(vault_id, kind, object_id, MAX_BACKLINKS)
        rows = await self.notes.with_heads(vault_id, ids)

        return Backlinks(object=self.link(kind, object_id, labels[(kind, object_id)]), notes=await self.summaries(rows))

    async def graph(self, vault_id: int, include_archived: bool = False) -> NoteGraph:
        """
        The vault's notes, the objects they reference and each reference.

        Every note is a node, referenced or not; a referenced object that
        is missing is a node with `exists: false`. At most 5,000 edges.

        Raises:
            NotFoundError: The vault does not exist.
        """

        await self.vault(vault_id)

        edges = await self.links.edges(vault_id, include_archived, MAX_GRAPH_EDGES + 1)
        truncated = len(edges) > MAX_GRAPH_EDGES
        edges = edges[:MAX_GRAPH_EDGES]

        targets = list(dict.fromkeys((LinkKind(kind), object_id) for _, kind, object_id in edges))
        labels = await self.labels(vault_id, targets)
        notes = await self.notes.listing(vault_id, include_archived)

        nodes = {key(LinkKind.NOTE, note_id): node(LinkKind.NOTE, note_id, title) for note_id, title in notes}

        for kind, object_id in targets:
            nodes.setdefault(key(kind, object_id), node(kind, object_id, labels.get((kind, object_id))))

        links = [GraphEdge(source=key(LinkKind.NOTE, note_id), target=key(LinkKind(kind), object_id)) for note_id, kind, object_id in edges]

        return NoteGraph(nodes=list(nodes.values()), edges=links, truncated=truncated)
