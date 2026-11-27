"""
Chunked HTTP body streaming.
"""

from typing import Any, Callable, Optional

from aiohttp import web

from app.core.proxy.constants import BUFFER_SIZE


async def stream_body(
    source:      Any,
    destination: web.StreamResponse,
    tap:         Optional[Callable[[bytes], None]] = None,
) -> None:
    """
    Stream the response body from upstream to the client in 64 KB chunks.

    Args:
        source: aiohttp client response.
        destination: Response being written to the client.
        tap: Optional callback receiving a copy of every chunk.
    """

    while True:
        chunk = await source.content.read(BUFFER_SIZE)

        if not chunk:
            break

        if tap is not None:
            tap(chunk)

        await destination.write(chunk)
