"""
Intruder strategies, plans and estimates: the order and total of each
strategy, lazy generation from any index, how payload sets feed
positions, and the problems and quotas that stop an attack from
starting.
"""

import itertools
import time

import pytest

from app.core.intruder import PlanError, Quota, build_plan, estimate
from app.core.intruder.strategies import plan, total


POSITIONS = ('1', '2', '3')

SETS = {'1': '1', '2': '2', '3': '3'}

COUNTS = {'1': 2, '2': 3, '3': 1}


def assignments(strategy: str, start: int = 0) -> list:
    """
    (index, {position: item}) of every request.
    """

    return [(index, {name: item for name, _key, item in found}) for index, found in plan(strategy, POSITIONS, SETS, COUNTS, start)]


def test_sniper_takes_one_position_at_a_time() -> None:
    """
    Position 1 through its set, then 2, then 3; the others keep their base.
    """

    assert total('sniper', POSITIONS, SETS, COUNTS) == 6
    assert assignments('sniper') == [(0, {'1': 0}), (1, {'1': 1}), (2, {'2': 0}), (3, {'2': 1}), (4, {'2': 2}), (5, {'3': 0})]
    assert assignments('sniper', 3) == [(3, {'2': 1}), (4, {'2': 2}), (5, {'3': 0})]


def test_battering_ram_puts_the_same_payload_everywhere() -> None:
    """
    One set feeds every position; item i goes everywhere in request i.
    """

    shared = {'1': '*', '2': '*', '3': '*'}

    assert total('battering_ram', POSITIONS, shared, {'*': 3}) == 3
    assert [dict((name, item) for name, _key, item in found) for _index, found in plan('battering_ram', POSITIONS, shared, {'*': 3})] == [
        {'1': 0, '2': 0, '3': 0}, {'1': 1, '2': 1, '3': 1}, {'1': 2, '2': 2, '3': 2},
    ]


def test_pitchfork_steps_together_and_stops_at_the_shortest() -> None:
    """
    Item i of every set together; the total is the smallest set.
    """

    assert total('pitchfork', POSITIONS, SETS, COUNTS) == 1
    assert total('pitchfork', POSITIONS[:2], SETS, COUNTS) == 2
    assert [item for _index, item in plan('pitchfork', POSITIONS[:2], SETS, COUNTS)] == [(('1', '1', 0), ('2', '2', 0)), (('1', '1', 1), ('2', '2', 1))]


def test_cluster_bomb_is_every_combination_with_position_one_fastest() -> None:
    """
    The cartesian product, position 1 changing fastest, from any index.
    """

    found = assignments('cluster_bomb')

    assert total('cluster_bomb', POSITIONS, SETS, COUNTS) == 6
    assert [item for _index, item in found] == [
        {'1': 0, '2': 0, '3': 0}, {'1': 1, '2': 0, '3': 0}, {'1': 0, '2': 1, '3': 0},
        {'1': 1, '2': 1, '3': 0}, {'1': 0, '2': 2, '3': 0}, {'1': 1, '2': 2, '3': 0},
    ]
    assert assignments('cluster_bomb', 4) == found[4:]


def test_huge_cluster_bomb_is_never_materialised() -> None:
    """
    A trillion-request cluster bomb is counted exactly and generated
    lazily from its first and its last index at once.
    """

    counts = {'1': 1_000_000, '2': 1_000_000}
    started = time.monotonic()

    first = list(itertools.islice(plan('cluster_bomb', ('1', '2'), {'1': '1', '2': '2'}, counts), 3))
    last = list(plan('cluster_bomb', ('1', '2'), {'1': '1', '2': '2'}, counts, 10 ** 12 - 2))

    assert total('cluster_bomb', ('1', '2'), {'1': '1', '2': '2'}, counts) == 10 ** 12
    assert first[2] == (2, (('1', '1', 2), ('2', '2', 0)))
    assert last == [(10 ** 12 - 2, (('1', '1', 999_998), ('2', '2', 999_999))), (10 ** 12 - 1, (('1', '1', 999_999), ('2', '2', 999_999)))]
    assert time.monotonic() - started < 1


def test_empty_sets_and_no_positions_send_nothing() -> None:
    """
    A set of size zero empties pitchfork and cluster bomb; no positions
    means no requests.
    """

    assert total('cluster_bomb', ('1', '2'), {'1': '1', '2': '2'}, {'1': 0, '2': 5}) == 0
    assert list(plan('cluster_bomb', ('1', '2'), {'1': '1', '2': '2'}, {'1': 0, '2': 5})) == []
    assert total('sniper', (), {}, {}) == 0


def config(strategy: str, sets: list, template: str = 'GET /§a§/§b§ HTTP/1.1\r\n\r\n', **extra) -> dict:
    """
    A stored configuration.
    """

    return {'scheme': 'http', 'host': 'a.test', 'port': 80, 'template': template, 'strategy': strategy, 'payload_sets': sets, **extra}


def inline(*values: str, position=None) -> dict:
    """
    An inline set.
    """

    found = {'source': {'kind': 'list', 'values': list(values)}}

    if position is not None:
        found['position'] = position

    return found


def test_shared_set_feeds_positions_without_their_own() -> None:
    """
    Sets are keyed by position; the shared set fills the gaps; a battering
    ram uses the shared set, else position 1's.
    """

    mixed = build_plan(config('sniper', [inline('x', 'y'), inline('z', position='2')]))
    ram = build_plan(config('battering_ram', [inline('x', position='1'), inline('q', position='2')]))

    assert mixed.set_for == {'1': '*', '2': '2'} and mixed.total(mixed.counts({})) == 3
    assert ram.set_for == {'1': '1', '2': '1'} and ram.unused == ('2',)


@pytest.mark.parametrize('sets, field', [
    ([inline('x', position='9')], 'payload_sets[0].position'),
    ([inline('x', position='1'), inline('y', position='1')], 'payload_sets[1].position'),
    ([{'source': {'kind': 'numbers', 'start': 0, 'stop': 5, 'step': 0}}], 'payload_sets[0].source.step'),
    ([{'source': {'kind': 'list', 'values': ['a']}, 'processing': [{'op': 'hash', 'algorithm': 'crc'}]}], 'payload_sets[0].processing[0].algorithm'),
])
def test_invalid_sets_are_refused_with_their_field(sets: list, field: str) -> None:
    """
    Unknown positions, duplicate sets and invalid sources or steps fail
    naming the field.
    """

    with pytest.raises(PlanError) as error:
        build_plan(config('sniper', sets))

    assert error.value.field == field


def test_estimate_reports_problems_warnings_and_quotas() -> None:
    """
    Missing sets and empty sets are problems; unused sets and uneven
    pitchfork sets are warnings; the request and agent rate quotas apply.
    """

    missing = build_plan(config('sniper', [inline('x', position='1')]))
    uneven = build_plan(config('pitchfork', [inline('x', 'y', position='1'), inline('z', position='2')]))
    huge = build_plan(config('cluster_bomb', [{'source': {'kind': 'numbers', 'start': 0, 'stop': 999}}], options={'rate': 20}))
    empty = build_plan(config('sniper', [inline()]))

    assert estimate(missing, missing.counts({}), Quota.for_actor(False)).problems == ['Position 2 has no payload set']
    assert 'pitchfork stops after the shortest (1)' in estimate(uneven, uneven.counts({}), Quota.for_actor(False)).warnings[0]

    user = estimate(huge, huge.counts({}), Quota.for_actor(False))
    agent = estimate(huge, huge.counts({}), Quota.for_actor(True))

    assert user.total == 1_000_000 and user.problems == ['1,000,000 requests is more than one attack may send (100,000)']
    assert len(agent.problems) == 2 and 'at most 10 requests per second' in agent.problems[1]
    assert estimate(empty, empty.counts({}), Quota.for_actor(False)).problems == ['The attack would send no requests: a payload set is empty']


def test_template_without_positions_cannot_start() -> None:
    """
    A template without markers compiles as a draft but cannot start.
    """

    compiled = build_plan(config('sniper', [inline('x')], template='GET / HTTP/1.1\r\n\r\n'))

    assert compiled.problems() == ['The template has no positions; mark at least one with §...§']
    assert compiled.total(compiled.counts({})) == 0
