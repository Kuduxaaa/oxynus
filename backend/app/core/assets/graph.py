"""
Graph shaping: which nodes and edges a graph view returns, and the
layout hints that come with them.

Pure functions over rows the service has read. A focus graph walks the
stored relations breadth first, both directions, up to a depth; a filter
graph takes the assets a filter selects. Both stop at a node budget and
say so (`truncated`). Nothing here, and nothing that calls it, sends
traffic: expanding a node only reads what is already stored.

Node ids are `asset:<id>`, `finding:<id>` and `target:<id>`. Every node
carries a `level` (top-down layer: domain 0 ... parameter 4, finding 5,
target -1) and a `group` (the registrable domain of its host, or the
asset type for host-less assets), so the interface can lay out and
cluster without re-deriving the hierarchy.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from app.core.assets.hosts import registrable_domain
from app.core.assets.types import LEVELS, AssetType


FINDING_LEVEL = 5

TARGET_LEVEL = -1

Pair = Tuple[int, Optional[int]]
"""
(source asset, target asset or None) of a relation.
"""


@dataclass
class Walk:
    """
    A breadth-first walk over stored relations, one level at a time.

    Attributes:
        asset_ids: Assets reached, focus first, in discovery order.
        frontier: Assets reached by the last level.
        truncated: The node budget stopped the walk.
        depth_reached: Levels that reached a new asset.
    """

    asset_ids:     List[int] = field(default_factory=list)
    frontier:      List[int] = field(default_factory=list)
    truncated:     bool = False
    depth_reached: int = 0

    @classmethod
    def start(cls, focus: int) -> 'Walk':
        """
        A walk at its focus asset.
        """

        return cls(asset_ids=[focus], frontier=[focus])

    def step(self, pairs: Iterable[Pair], budget: int) -> None:
        """
        Take one level: every asset an edge of the frontier reaches, in
        id order, until the budget is spent.

        Args:
            pairs: (source, target) of the edges touching the frontier.
            budget: Most assets in the walk.
        """

        seen = set(self.asset_ids)
        current = set(self.frontier)
        reached: List[int] = []

        for source, target in sorted(pairs, key=lambda pair: (pair[0], pair[1] or 0)):
            if target is None:
                continue

            for other, near in ((target, source), (source, target)):
                if near not in current or other in seen:
                    continue

                if len(self.asset_ids) >= budget:
                    self.truncated = True
                    self.frontier = []

                    return

                seen.add(other)
                self.asset_ids.append(other)
                reached.append(other)

        self.frontier = reached

        if reached:
            self.depth_reached += 1


def group_of(asset_type: str, host: Optional[str]) -> str:
    """
    The cluster an asset belongs to: its host's registrable domain, the
    host itself for addresses, or its type.
    """

    if host:
        return registrable_domain(host) or host

    return asset_type


def asset_node(row: Dict[str, Any], degree: int) -> Dict[str, Any]:
    """
    One asset node.
    """

    kind = AssetType(row['type'])

    return {
        'id':            f'asset:{row["id"]}',
        'kind':          'asset',
        'object_id':     row['id'],
        'type':          kind.value,
        'label':         row['value'],
        'review':        row['review'],
        'scope':         row['scope'],
        'active':        row['active'],
        'confidence':    row['confidence'],
        'finding_count': row.get('finding_count', 0),
        'level':         LEVELS.get(kind, 3),
        'group':         group_of(kind.value, row.get('host')),
        'degree':        degree,
    }


def peer_node(kind: str, object_id: int, label: Optional[str], extra: Dict[str, Any]) -> Dict[str, Any]:
    """
    A finding or target node; `missing` when the object is gone.
    """

    return {
        'id':        f'{kind}:{object_id}',
        'kind':      kind,
        'object_id': object_id,
        'label':     label or f'{kind} {object_id}',
        'missing':   label is None,
        'level':     FINDING_LEVEL if kind == 'finding' else TARGET_LEVEL,
        'group':     None,
        **extra,
    }


def groups(nodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Clusters of the returned nodes, largest first.
    """

    counts: Dict[str, int] = {}

    for node in nodes:
        if node.get('group'):
            counts[node['group']] = counts.get(node['group'], 0) + 1

    return [{'id': name, 'label': name, 'node_count': count} for name, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]
