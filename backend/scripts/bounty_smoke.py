"""
An opt-in smoke test of a bug bounty adapter against a real researcher
account (`docs/guides/programs.md`).

It runs only when its credentials are set, reads a little, and can
never write: every request passes through a guard that refuses any
method but GET before it leaves the machine, so no report, draft or
setting can be created or changed. Nothing is stored.

    PHANTOM_SMOKE_PROVIDER=hackerone PHANTOM_SMOKE_USERNAME=... PHANTOM_SMOKE_TOKEN=... python -m scripts.bounty_smoke

It checks the credentials, lists the first page of programs, reads the
first program's details and scope, and counts the account's reports,
then prints what it read (names and counts only, never report content).
Exit code 0 means every step worked, 1 that one failed, 2 that it was
not configured.
"""

import asyncio
import os
import sys

from typing import Any, Dict, Optional

import httpx

from app.core.bounty.bugcrowd import BugcrowdProvider
from app.core.bounty.hackerone import HackerOneProvider
from app.core.bounty.types import ProviderError


PROVIDERS = {'hackerone': HackerOneProvider, 'bugcrowd': BugcrowdProvider}


class ReadOnly(httpx.AsyncBaseTransport):
    """
    A transport that sends GET requests only and refuses anything else
    before it reaches the network.
    """

    def __init__(self, inner: Optional[httpx.AsyncBaseTransport] = None):
        self.inner = inner or httpx.AsyncHTTPTransport()
        self.sent = 0

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.method != 'GET':
            raise RuntimeError(f'Refused {request.method} {request.url.path}: the smoke test only reads')

        self.sent += 1

        return await self.inner.handle_async_request(request)

    async def aclose(self) -> None:
        await self.inner.aclose()


async def smoke(provider_name: str, username: str, token: str, transport: Optional[httpx.AsyncBaseTransport] = None) -> Dict[str, Any]:
    """
    Run the read-only checks; returns what was read.

    Raises:
        ProviderError: A step failed on the platform.
    """

    guard = ReadOnly(transport)
    provider = PROVIDERS[provider_name](username, token, transport=guard)
    result: Dict[str, Any] = {'provider': provider_name}

    try:
        await provider.identity()
        result['credentials'] = 'accepted'

        page = await provider.programs()
        result['programs_on_first_page'] = len(page.programs)

        if page.programs:
            first = page.programs[0]
            details = await provider.program(first.handle)
            result['first_program'] = details.name
            result['first_program_scope_items'] = len(await provider.scopes(first.handle))

        result['reports'] = len(await provider.reports())

    finally:
        await provider.close()

    result['requests'] = guard.sent

    return result


def main() -> int:
    provider = os.environ.get('PHANTOM_SMOKE_PROVIDER', '').strip().lower()
    username = os.environ.get('PHANTOM_SMOKE_USERNAME', '').strip()
    token = os.environ.get('PHANTOM_SMOKE_TOKEN', '').strip()

    if provider not in PROVIDERS or not username or not token:
        print('Not configured: set PHANTOM_SMOKE_PROVIDER (hackerone or bugcrowd), PHANTOM_SMOKE_USERNAME and PHANTOM_SMOKE_TOKEN.')

        return 2

    try:
        result = asyncio.run(smoke(provider, username, token))

    except ProviderError as error:
        print(f'Failed: {error.code}: {error}')

        return 1

    for key, value in result.items():
        print(f'{key}: {value}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
