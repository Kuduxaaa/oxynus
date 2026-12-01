"""
The opt-in smoke test: it does nothing unless configured, reads through
an adapter with a guard that refuses every method but GET before the
network, and reports names and counts only.
"""

import asyncio

import httpx
import pytest

from scripts.bounty_smoke import ReadOnly, main, smoke
from tests.bounty_fixtures import HackerOneFixture, program, report, scope


def test_it_reads_through_the_guard() -> None:
    server = HackerOneFixture(programs=[program('acme', 'Acme')], scopes={'acme': [scope('1', 'URL', 'https://a.test')]}, reports=[report('r1', 'IDOR', 'triaged')])
    result = asyncio.run(smoke('hackerone', 'alice', 'tok', server.transport()))

    assert result['credentials'] == 'accepted' and result['programs_on_first_page'] == 1
    assert result['first_program'] == 'Acme' and result['first_program_scope_items'] == 1 and result['reports'] == 1
    assert result['requests'] == len(server.calls)


def test_the_guard_refuses_writes() -> None:
    guard = ReadOnly(httpx.MockTransport(lambda request: httpx.Response(200)))

    async def post() -> None:
        async with httpx.AsyncClient(transport=guard, base_url='https://api.hackerone.com') as client:
            await client.post('/v1/hackers/report_intents', json={})

    with pytest.raises(RuntimeError, match='only reads'):
        asyncio.run(post())

    assert guard.sent == 0


def test_it_does_nothing_unless_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ('PHANTOM_SMOKE_PROVIDER', 'PHANTOM_SMOKE_USERNAME', 'PHANTOM_SMOKE_TOKEN'):
        monkeypatch.delenv(name, raising=False)

    assert main() == 2
