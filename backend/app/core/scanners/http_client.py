"""
HTTP client used by the scanner, crawler and signature engine.

Responses are streamed and read only up to `max_body` bytes, so a target
serving a huge file cannot exhaust memory during a scan. System proxy
settings are ignored: scan traffic goes straight to the target unless a
proxy is passed explicitly, so it never loops back into Phantom's own
intercepting proxy.
"""

from typing import Any, Dict, Optional

import httpx


DEFAULT_MAX_BODY = 5 * 1024 * 1024


class HTTPClient:
    """
    Thin async wrapper around httpx returning plain response dictionaries.

    Attributes:
        timeout: Request timeout in seconds.
        follow_redirects: Whether httpx follows redirects itself.
        max_body: Maximum number of response body bytes read.
    """

    def __init__(
        self,
        timeout:          int = 30,
        follow_redirects: bool = False,
        proxy:            Optional[str] = None,
        headers:          Optional[Dict[str, str]] = None,
        max_body:         int = DEFAULT_MAX_BODY,
    ):
        self.timeout = timeout
        self.follow_redirects = follow_redirects
        self.max_body = max_body

        self.client = httpx.AsyncClient(
            timeout          = timeout,
            follow_redirects = follow_redirects,
            verify           = False,
            proxy            = proxy,
            trust_env        = False,
            headers          = headers or {},
            limits           = httpx.Limits(max_connections=100, max_keepalive_connections=20),
        )

    async def request(
        self,
        method:  str,
        url:     str,
        headers: Optional[Dict[str, str]] = None,
        body:    Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request.

        Args:
            method: HTTP method.
            url: Absolute URL.
            headers: Extra request headers.
            body: Request body.

        Returns:
            Response dictionary with url, status_code, headers, body, raw,
            elapsed and `truncated`; on failure status_code is 0 and `error`
            describes the problem.
        """

        try:
            async with self.client.stream(method, url, headers=headers, content=body) as response:
                chunks = []
                size = 0
                truncated = False

                async for chunk in response.aiter_bytes():
                    room = self.max_body - size

                    if len(chunk) >= room:
                        chunks.append(chunk[:room])
                        truncated = True
                        break

                    chunks.append(chunk)
                    size += len(chunk)

                content = b''.join(chunks)
                encoding = response.encoding or 'utf-8'

                return {
                    'url':         str(response.url),
                    'status_code': response.status_code,
                    'headers':     dict(response.headers),
                    'body':        content.decode(encoding, errors='replace'),
                    'raw':         content.decode('utf-8', errors='ignore'),
                    'elapsed':     response.elapsed.total_seconds() if hasattr(response, '_elapsed') else 0.0,
                    'truncated':   truncated,
                }

        except Exception as error:
            return {
                'url':         url,
                'status_code': 0,
                'headers':     {},
                'body':        '',
                'raw':         '',
                'error':       str(error),
            }

    async def close(self) -> None:
        """
        Close the underlying connection pool.
        """

        await self.client.aclose()
