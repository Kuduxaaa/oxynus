"""
Intruder lifecycle: pause stops issuing while requests in flight finish,
resume continues without gaps or repeats, cancel keeps results, quotas
refuse before anything is sent, a restart leaves attacks paused (never
resumed on its own), and deleting a running attack stops it.
"""

import asyncio
import time

from datetime import datetime, timezone
from typing import Iterator

import pytest

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.database import build_engine
from app.main import create_app
from app.models import Attack, AttackResult
from app.runtime.intruder import RESTART_REASON
from app.runtime.intruder.rate import TokenBucket
from tests.conftest import _create_schema
from tests.intruder_support import API, action, attacks_url, create, finished, get, results, target_server, template, wait_for


def slow(client: TestClient, vault_id: int, target, count: int, ms: int = 150, concurrency: int = 2) -> dict:
    """
    A draft of `count` slow requests.
    """

    return create(
        client, vault_id, target,
        template     = template(f'/slow?ms={ms}&i=§0§'),
        payload_sets = [{'source': {'kind': 'numbers', 'start': 0, 'stop': count - 1}}],
        options      = {'concurrency': concurrency, 'rate': 50, 'retries': 0},
    )


def test_pause_lets_requests_finish_and_resume_continues(client: TestClient, vault: dict) -> None:
    """
    Pause stops issuing at once; what was in flight is written; resume
    sends the rest, so every request is sent exactly once.
    """

    with target_server() as target:
        attack = slow(client, vault['id'], target, 12)
        action(client, vault['id'], attack['id'], 'start')
        wait_for(client, vault['id'], attack['id'], lambda item: item['sent'] >= 2)

        paused = action(client, vault['id'], attack['id'], 'pause')
        settled = finished(client, vault['id'], attack['id'])
        rows = results(client, vault['id'], attack['id'])

        time.sleep(0.4)
        after_pause = len(target.received)

        action(client, vault['id'], attack['id'], 'resume')
        done = finished(client, vault['id'], attack['id'])
        everything = results(client, vault['id'], attack['id'])
        sent = sorted(int(item['query'].split('i=')[1]) for item in target.received)

    assert paused['status'] == 'paused' and settled['status'] == 'paused'
    assert settled['next_index'] == settled['sent'] == len(rows) == after_pause < 12
    assert [row['index'] for row in rows] == list(range(len(rows)))
    assert done['status'] == 'completed' and done['sent'] == 12 and done['finished_at']
    assert [row['index'] for row in everything] == list(range(12)) and sent == list(range(12))


def test_cancel_keeps_results_and_is_final(client: TestClient, vault: dict) -> None:
    """
    Cancel ends the attack: requests in flight are abandoned, finished
    results stay, nothing more is sent, and it cannot resume.
    """

    with target_server() as target:
        attack = slow(client, vault['id'], target, 30)
        action(client, vault['id'], attack['id'], 'start')
        wait_for(client, vault['id'], attack['id'], lambda item: item['sent'] >= 2)

        cancelled = action(client, vault['id'], attack['id'], 'cancel')
        settled = finished(client, vault['id'], attack['id'])
        count = len(target.received)

        time.sleep(0.5)

        assert len(target.received) == count

    assert cancelled['status'] == 'cancelled' and settled['status'] == 'cancelled' and settled['finished_at']
    assert 2 <= settled['sent'] < 30 and len(results(client, vault['id'], attack['id'])) == settled['sent']
    assert action(client, vault['id'], attack['id'], 'resume', 409)['error']['code'] == 'invalid_state'
    assert action(client, vault['id'], attack['id'], 'start', 409)['error']['code'] == 'invalid_state'


def test_quotas_refuse_before_anything_is_sent(client: TestClient, vault: dict) -> None:
    """
    Over 100,000 requests cannot start; a third running attack in a vault
    is refused; a draft whose host is out of scope cannot start.
    """

    with target_server() as target:
        huge = create(
            client, vault['id'], target, template=template('/§a§/§b§'), strategy='cluster_bomb',
            payload_sets=[{'source': {'kind': 'numbers', 'start': 0, 'stop': 999}}],
        )

        refused = action(client, vault['id'], huge['id'], 'start', 422)
        estimate = client.post(f'{attacks_url(vault["id"])}/{huge["id"]}/estimate').json()

        first = slow(client, vault['id'], target, 50, ms=1000, concurrency=1)
        second = slow(client, vault['id'], target, 50, ms=1000, concurrency=1)
        third = slow(client, vault['id'], target, 5)

        action(client, vault['id'], first['id'], 'start')
        action(client, vault['id'], second['id'], 'start')
        crowded = action(client, vault['id'], third['id'], 'start', 409)

        outside = create(client, vault['id'], None, scheme='http', host='evil.example', port=80, template=template('/§a§'), payload_sets=[{'source': {'kind': 'null', 'count': 1}}])
        out_of_scope = action(client, vault['id'], outside['id'], 'start', 422)

        action(client, vault['id'], first['id'], 'cancel')
        action(client, vault['id'], second['id'], 'cancel')
        finished(client, vault['id'], first['id'])
        finished(client, vault['id'], second['id'])

        paths = target.paths()

    assert refused['error']['details']['total'] == 1_000_000 and not estimate['can_start']
    assert crowded['error']['details'] == {'limit': 2}
    assert out_of_scope['error']['code'] == 'out_of_scope'
    assert all(path.startswith('/slow?ms=1000') for path in paths)


def test_deleting_a_running_attack_stops_it(client: TestClient, vault: dict) -> None:
    """
    Delete stops the run, then removes the attack and its results.
    """

    with target_server() as target:
        attack = slow(client, vault['id'], target, 40)
        action(client, vault['id'], attack['id'], 'start')
        wait_for(client, vault['id'], attack['id'], lambda item: item['sent'] >= 1)

        assert client.delete(f'{attacks_url(vault["id"])}/{attack["id"]}').status_code == 204

        count = len(target.received)
        time.sleep(0.5)

        assert len(target.received) == count

    assert client.get(f'{attacks_url(vault["id"])}/{attack["id"]}/results').status_code == 404


@pytest.fixture
def fresh(settings: Settings) -> Iterator[Settings]:
    """
    Settings of a database created once, for applications started in turn.
    """

    asyncio.run(_create_schema(settings.DATABASE_URL))

    yield settings


def application(settings: Settings) -> TestClient:
    """
    A new application instance on the same database.
    """

    factory = async_sessionmaker(build_engine(settings.DATABASE_URL), class_=AsyncSession, expire_on_commit=False)

    return TestClient(create_app(settings, factory))


def test_stopping_the_workstation_pauses_running_attacks(fresh: Settings) -> None:
    """
    A stop marks a running attack paused at its first request not
    finished; the next start does not resume it; the user resumes it and
    every request has exactly one result.
    """

    with target_server() as target:
        with application(fresh) as first:
            vault = first.post(f'{API}/vaults', json={'name': 'Lab', 'target_domain': '127.0.0.1'}).json()
            attack = slow(first, vault['id'], target, 20, ms=200, concurrency=1)
            action(first, vault['id'], attack['id'], 'start')
            wait_for(first, vault['id'], attack['id'], lambda item: item['sent'] >= 2)

        with application(fresh) as second:
            stopped = get(second, vault['id'], attack['id'])
            time.sleep(0.4)

            assert get(second, vault['id'], attack['id'])['sent'] == stopped['sent']

            rows = results(second, vault['id'], attack['id'])
            action(second, vault['id'], attack['id'], 'resume')
            done = finished(second, vault['id'], attack['id'])
            everything = results(second, vault['id'], attack['id'])

    assert stopped['status'] == 'paused' and 'stopped while the attack was running' in stopped['error']
    assert stopped['next_index'] == len(rows) and [row['index'] for row in rows] == list(range(len(rows)))
    assert done['status'] == 'completed' and [row['index'] for row in everything] == list(range(20))


def test_attacks_left_running_by_a_crash_resume_at_their_first_gap(client: TestClient, vault: dict) -> None:
    """
    An attack stored as running when the workstation starts is paused at
    its first missing result; resuming skips results stored past it.
    """

    with target_server() as target:
        async def store() -> int:
            """
            An attack interrupted with results 0, 1, 2 and 4 stored.
            """

            async with client.app.state.container.session_factory() as session:
                attack = Attack(
                    vault_id     = vault['id'],
                    name         = 'crashed',
                    status       = 'running',
                    strategy     = 'sniper',
                    scheme       = 'http',
                    host         = '127.0.0.1',
                    port         = target.port,
                    template     = 'GET /r/§x§ HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n',
                    positions    = [],
                    payload_sets = [{'source': {'kind': 'list', 'values': ['a', 'b', 'c', 'd', 'e', 'f']}}],
                    options      = {'rate': 50},
                    total        = 6,
                    sent         = 4,
                )

                session.add(attack)
                await session.flush()

                for index in (0, 1, 2, 4):
                    session.add(AttackResult(attack_id=attack.id, idx=index, method='GET', url='http://x/', observed_at=datetime.now(timezone.utc)))

                await session.commit()

                return attack.id

        attack_id = client.portal.call(store)
        client.portal.call(client.app.state.container.intruder.recover)
        recovered = get(client, vault['id'], attack_id)

        action(client, vault['id'], attack_id, 'resume')
        done = finished(client, vault['id'], attack_id)
        paths = target.paths()

    assert (recovered['status'], recovered['next_index'], recovered['error']) == ('paused', 3, RESTART_REASON)
    assert paths == ['/r/d', '/r/f']
    assert done['status'] == 'completed' and done['sent'] == 6
    assert [row['index'] for row in results(client, vault['id'], attack_id)] == list(range(6))


def test_token_bucket_paces_evenly() -> None:
    """
    The first token is immediate, each later one follows at the rate.
    """

    async def measure() -> float:
        """
        Time five tokens at 20 per second.
        """

        bucket = TokenBucket(20)
        started = time.monotonic()

        for _ in range(5):
            await bucket.acquire()

        return time.monotonic() - started

    assert 0.17 <= asyncio.run(measure()) <= 0.4
