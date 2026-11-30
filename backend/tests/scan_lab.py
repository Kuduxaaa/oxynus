"""
A deterministic scan lab for detection benchmarks: one local server in
two modes.

- `vulnerable` answers like a careless application: `/search?q=` and
  the other reflection points echo input unencoded, `/product?id=` with
  a quote returns a MySQL error, `?url=` pointing at the cloud metadata
  address returns the metadata listing (server-side request forgery),
  `/api/user` returns JSON with a token,
  and every response carries version headers.
- `hardened` serves the same routes the careful way: input HTML-escaped,
  no database errors, no secrets, no version headers.

Every request is counted, so benchmarks can bound resource use.
"""

import asyncio
import html
import threading

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterator, List

from aiohttp import web


REFLECTION_PARAMS = ('q', 'name', 'id', 'title', 'text', 'cat', 'url', 'redirect', 'next', 'file', 'page')

MYSQL_ERROR = "You have an error in your SQL syntax; check the manual that corresponds to your MySQL server version for the right syntax to use near ''' at line 1"


@dataclass
class Lab:
    mode: str
    port: int = 0
    requests: List[str] = field(default_factory=list)

    @property
    def url(self) -> str:
        return f'http://127.0.0.1:{self.port}'


def answer(lab: Lab, request: web.Request) -> web.Response:
    lab.requests.append(f'{request.method} {request.path_qs}')
    vulnerable = lab.mode == 'vulnerable'
    headers = {'X-Powered-By': 'PHP/5.4.1', 'Server': 'Apache/2.2.15'} if vulnerable else {}

    if request.path == '/api/user':
        body: Dict[str, Any] = {'user': {'id': 7, 'name': 'lab'}}

        if vulnerable:
            body['user']['token'] = 'lab-session-token-0123456789'

        return web.json_response(body, headers=headers)

    if request.path == '/product' and "'" in request.query.get('id', '') and vulnerable:
        return web.Response(status=500, text=f'<html><body><b>Warning</b>: {MYSQL_ERROR}</body></html>', content_type='text/html', headers=headers)

    fetched = request.query.get('url', '')

    if vulnerable and fetched.startswith('http://169.254.169.254/latest/meta-data'):
        return web.Response(text='ami-id\nami-launch-index\nhostname\ninstance-id\nlocal-hostname\n', headers=headers)

    reflected = [request.query[name] for name in REFLECTION_PARAMS if name in request.query and request.path != '/product']
    shown = ' '.join(value if vulnerable else html.escape(value) for value in reflected)

    return web.Response(text=f'<html><head><title>Lab</title></head><body><p>Results for {shown}</p></body></html>', content_type='text/html', headers=headers)


@contextmanager
def serving(lab: Lab, handler: Callable[[Lab, web.Request], web.Response]) -> Iterator[Lab]:
    """
    Serve `handler` for `lab` on 127.0.0.1 in its own thread and loop.
    """

    loop = asyncio.new_event_loop()
    ready = threading.Event()
    state: Dict[str, Any] = {}

    async def start() -> None:
        app = web.Application()
        app.router.add_route('*', '/{tail:.*}', lambda request: handler(lab, request))
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, '127.0.0.1', 0)
        await site.start()
        state['runner'] = runner
        lab.port = site._server.sockets[0].getsockname()[1]

    def run() -> None:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(start())
        ready.set()
        loop.run_forever()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    ready.wait(10)

    try:
        yield lab
    finally:
        asyncio.run_coroutine_threadsafe(state['runner'].cleanup(), loop).result(10)
        loop.call_soon_threadsafe(loop.stop)
        thread.join(10)


@contextmanager
def scan_lab(mode: str) -> Iterator[Lab]:
    """
    Run the lab on 127.0.0.1 in its own thread and loop.
    """

    with serving(Lab(mode=mode), answer) as lab:
        yield lab
