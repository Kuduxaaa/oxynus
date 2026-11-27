"""
Attack strategies as lazy generators.

A strategy turns the positions of a template and the sizes of their
payload sets into a sequence of requests. Each request is a tuple of
assignments `(position, set_key, item_index)`; a position without an
assignment keeps its base value. Nothing is materialised: a cluster bomb
of a million requests is generated one request at a time, and every
generator can start at any index in constant time, which is how a paused
attack resumes.

| Strategy | Requests | Order |
|---|---|---|
| `sniper` | sum of the set sizes of the positions | position 1 through its set, then position 2, ...; the others keep their base value |
| `battering_ram` | size of the one set | the same payload in every position |
| `pitchfork` | the smallest set size | item i of every position's set together |
| `cluster_bomb` | product of the set sizes | every combination; position 1 changes fastest |
"""

from typing import Dict, Iterator, Mapping, Sequence, Tuple


STRATEGIES = ('sniper', 'battering_ram', 'pitchfork', 'cluster_bomb')

Assignment = Tuple[str, str, int]

Request = Tuple[int, Tuple[Assignment, ...]]


def total(strategy: str, positions: Sequence[str], set_for: Mapping[str, str], counts: Mapping[str, int]) -> int:
    """
    Exact number of requests.

    Args:
        strategy: Strategy name.
        positions: Position names in order.
        set_for: Payload set key of each position.
        counts: Size of each payload set.

    Returns:
        The number of requests; 0 without positions.
    """

    if not positions:
        return 0

    sizes = [counts[set_for[name]] for name in positions]

    if strategy == 'sniper':
        return sum(sizes)

    if strategy == 'battering_ram':
        return sizes[0]

    if strategy == 'pitchfork':
        return min(sizes)

    product = 1

    for size in sizes:
        product *= size

    return product


def plan(
    strategy:  str,
    positions: Sequence[str],
    set_for:   Mapping[str, str],
    counts:    Mapping[str, int],
    start:     int = 0,
) -> Iterator[Request]:
    """
    Generate requests from an index on.

    Args:
        strategy: Strategy name.
        positions: Position names in order.
        set_for: Payload set key of each position.
        counts: Size of each payload set.
        start: First request index.

    Yields:
        (index, assignments).
    """

    size = total(strategy, positions, set_for, counts)

    if strategy == 'sniper':
        yield from sniper(positions, set_for, counts, start, size)

        return

    for index in range(max(start, 0), size):
        if strategy == 'cluster_bomb':
            yield index, cluster(index, positions, set_for, counts)

        else:
            yield index, tuple((name, set_for[name], index) for name in positions)


def sniper(positions: Sequence[str], set_for: Mapping[str, str], counts: Mapping[str, int], start: int, size: int) -> Iterator[Request]:
    """
    One position at a time.
    """

    offset = 0

    for name in positions:
        count = counts[set_for[name]]

        for item in range(max(start - offset, 0), count):
            yield offset + item, ((name, set_for[name], item),)

        offset += count

        if offset >= size:
            return


def cluster(index: int, positions: Sequence[str], set_for: Mapping[str, str], counts: Mapping[str, int]) -> Tuple[Assignment, ...]:
    """
    Decode a cluster bomb index as a mixed-radix number, position 1 first.
    """

    found = []

    for name in positions:
        count = counts[set_for[name]]
        found.append((name, set_for[name], index % count))
        index //= count

    return tuple(found)


def describe(strategy: str) -> str:
    """
    One-line explanation of a strategy.
    """

    explanations: Dict[str, str] = {
        'sniper':        'Each position in turn through its payloads; the others keep their base value.',
        'battering_ram': 'The same payload in every position at once.',
        'pitchfork':     'Payload i of every position together; stops at the shortest set.',
        'cluster_bomb':  'Every combination of the payloads of all positions.',
    }

    return explanations[strategy]
