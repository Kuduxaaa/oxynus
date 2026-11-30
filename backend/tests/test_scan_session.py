"""
A scan given a session (`Authorization` or `Cookie` in its headers)
stops with the reason when the target keeps refusing it, instead of
running every request blindly; a scan without a session is not stopped
by 401 answers.
"""

import asyncio

import pytest

from aiohttp import web

from app.core.scope import ScopePolicy
from app.engines.http import SESSION_LIMIT, ScopedHTTPClient, SessionRejected
from tests.scan_lab import Lab, serving


def refusing(lab: Lab, request: web.Request) -> web.Response:
    lab.requests.append(request.path)

    return web.Response(status=401, text='login required')


def send(base: str, headers: dict, count: int) -> int:
    async def go() -> int:
        client = ScopedHTTPClient(ScopePolicy.from_rules({'in': ['127.0.0.1']}), timeout=5, headers=headers)
        sent = 0

        try:
            for index in range(count):
                await client.request('GET', f'{base}/p{index}')
                sent += 1
        finally:
            await client.close()

        return sent

    return asyncio.run(go())


def test_a_refused_session_stops_the_scan() -> None:
    with serving(Lab(mode='auth'), refusing) as lab:
        with pytest.raises(SessionRejected, match='session in the scan'):
            send(lab.url, {'Cookie': 'session=expired'}, SESSION_LIMIT + 10)

        assert len(lab.requests) == SESSION_LIMIT


def test_without_a_session_401s_are_findings_not_a_stop() -> None:
    with serving(Lab(mode='auth'), refusing) as lab:
        assert send(lab.url, {}, SESSION_LIMIT + 5) == SESSION_LIMIT + 5
