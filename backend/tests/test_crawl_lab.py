"""
Crawling in an owned lab: the crawler finds an SPA's API calls and
routes in its JavaScript, reads the OpenAPI document for GET parameters
(never calling other methods), follows nothing off-site or templated,
and reaches an account area only with the session the scan was given.
"""

import asyncio

from typing import Any, Dict, Optional

from app.core.scanners.crawler import Crawler
from app.core.scope import ScopePolicy
from app.engines.http import ScopedHTTPClient
from tests.crawl_lab import answer
from tests.scan_lab import Lab, serving


def crawl(base: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    async def go() -> Dict[str, Any]:
        client = ScopedHTTPClient(ScopePolicy.from_rules({'in': ['127.0.0.1']}), timeout=5, headers=headers or {})

        try:
            return await Crawler(client, max_depth=3, max_pages=40).crawl(f'{base}/')
        finally:
            await client.close()

    return asyncio.run(go())


def test_spa_routes_api_calls_and_openapi_are_found() -> None:
    with serving(Lab(mode='crawl'), answer) as lab:
        result = crawl(lab.url)

    requested = set(lab.requests)

    assert 'GET /static/app.js' in requested
    assert 'GET /api/items?page=1' in requested
    assert 'GET /api/users/me' in requested
    assert 'GET /dashboard' in requested
    assert 'GET /openapi.json' in requested
    assert not any('elsewhere' in line or '${' in line or line.startswith('POST') for line in lab.requests)
    assert '/api/items?page={{payload}}' in result['injection_paths']
    assert '/api/search?q={{payload}}&limit=' in result['injection_paths']
    assert not any(path.startswith('/api/orders') for path in result['injection_paths'])
    assert result['api_documents'] == 1


def test_account_area_needs_the_given_session() -> None:
    with serving(Lab(mode='crawl'), answer) as lab:
        async def go(headers: Dict[str, str]) -> Dict[str, Any]:
            client = ScopedHTTPClient(ScopePolicy.from_rules({'in': ['127.0.0.1']}), timeout=5, headers=headers)

            try:
                return await Crawler(client, max_depth=2, max_pages=10).crawl(f'{lab.url}/account')
            finally:
                await client.close()

        anonymous = asyncio.run(go({}))
        signed_in = asyncio.run(go({'Cookie': 'session=lab'}))

    assert '/account/settings?tab={{payload}}' not in anonymous['injection_paths']
    assert '/account/settings?tab={{payload}}' in signed_in['injection_paths']
