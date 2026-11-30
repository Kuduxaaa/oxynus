"""
Crawler engine.

Discovers same-origin pages, query parameters and GET forms, and publishes
them as `endpoints` (injection paths) for later stages.
"""

from typing import Any, Dict

from app.core.scanners.crawler import Crawler
from app.engines.base import Engine, ScanContext
from app.engines.registry import engine_registry


@engine_registry.register
class CrawlerEngine(Engine):
    """
    Same-origin crawler producing injection points.
    """

    name = 'crawler'
    title = 'Crawler'
    description = 'Follows same-origin links, script paths and API descriptions, and collects parameters and GET forms as injection points.'
    produces = ('endpoints',)

    async def run(self, context: ScanContext) -> Dict[str, Any]:
        """
        Crawl from the scan's base URL.

        Args:
            context: Shared scan context.

        Returns:
            Pages crawled, parameters and forms found.
        """

        options = context.config.get('crawl', {})
        max_pages = int(options.get('max_pages', 100))

        crawler = Crawler(
            http_client = context.http,
            max_depth   = int(options.get('depth', 3)),
            max_pages   = max_pages,
            concurrency  = int(context.config.get('http', {}).get('concurrency', 10)),
            api_metadata = bool(options.get('api_metadata', True)),
        )

        await context.log(f'Crawling {context.base_url} (depth {crawler.max_depth}, up to {max_pages} pages)')

        result = await crawler.crawl(context.base_url)
        endpoints = result.get('injection_paths', [])

        context.publish('endpoints', endpoints)

        await context.progress(self.name, result['pages_crawled'], result['pages_crawled'])
        await context.log(
            f'Crawled {result["pages_crawled"]} pages, found {result["parameters"]} parameters '
            f'and {result["forms_found"]} forms'
            + (f'; read {result["api_documents"]} API description(s)' if result.get('api_documents') else '')
        )

        return {
            'pages_crawled': result['pages_crawled'],
            'parameters':    result['parameters'],
            'forms':         result['forms_found'],
            'endpoints':     len(endpoints),
            'api_documents': result.get('api_documents', 0),
        }
