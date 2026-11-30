"""
The small part of the Chrome DevTools Protocol Phantom uses on its own
research browsers: the open pages, and a screenshot of one of them.

DevTools listens on loopback only (`launch.arguments`), on the port the
runtime chose; nothing here reaches another host.
"""

import base64
import itertools

from dataclasses import dataclass
from typing import Any, Dict, List

import aiohttp

from app.core.exceptions import InvalidStateError, NotFoundError


TIMEOUT_SECONDS = 15

MAX_SCREENSHOT_BYTES = 20 * 1024 * 1024


@dataclass(frozen=True)
class Page:
    """
    One open tab of the browser.

    Attributes:
        id: DevTools target id.
        url: Address shown in the tab.
        title: Document title.
    """

    id:    str
    url:   str
    title: str


class DevTools:
    """
    A DevTools endpoint on 127.0.0.1.

    Attributes:
        port: The browser's remote debugging port.
    """

    def __init__(self, port: int):
        self.port = port
        self._ids = itertools.count(1)

    def _url(self, path: str) -> str:
        return f'http://127.0.0.1:{self.port}{path}'

    async def _targets(self) -> List[Dict[str, Any]]:
        timeout = aiohttp.ClientTimeout(total=TIMEOUT_SECONDS)

        try:
            async with aiohttp.ClientSession(timeout=timeout, trust_env=False) as http:
                async with http.get(self._url('/json/list')) as response:
                    return await response.json(content_type=None)

        except (aiohttp.ClientError, TimeoutError) as error:
            raise InvalidStateError('The research browser does not answer on its DevTools port; close it and open it again', details={'error': str(error)}) from error

    async def pages(self) -> List[Page]:
        """
        The open tabs, in the browser's order; extensions, workers and
        other targets are left out.
        """

        return [
            Page(id=str(item.get('id')), url=str(item.get('url', '')), title=str(item.get('title', '')))
            for item in await self._targets()
            if item.get('type') == 'page'
        ]

    async def screenshot(self, page_id: str) -> bytes:
        """
        A PNG of what the tab shows now.

        Raises:
            NotFoundError: No open tab has this id (it was closed).
            InvalidStateError: The browser did not produce the image.
        """

        targets = {str(item.get('id')): item for item in await self._targets() if item.get('type') == 'page'}
        target = targets.get(page_id)

        if target is None or not target.get('webSocketDebuggerUrl'):
            raise NotFoundError('Research browser tab', page_id)

        result = await self._call(target['webSocketDebuggerUrl'], 'Page.captureScreenshot', {'format': 'png', 'captureBeyondViewport': False})
        data = result.get('data')

        if not isinstance(data, str) or len(data) > MAX_SCREENSHOT_BYTES * 4 // 3 + 4:
            raise InvalidStateError('The research browser returned no screenshot')

        return base64.b64decode(data)

    async def _call(self, socket_url: str, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send one command to a target and wait for its answer, ignoring
        the events sent meanwhile.
        """

        if not socket_url.startswith(f'ws://127.0.0.1:{self.port}/'):
            raise InvalidStateError('Unexpected DevTools address', details={'url': socket_url})

        command_id = next(self._ids)
        timeout = aiohttp.ClientTimeout(total=TIMEOUT_SECONDS)

        try:
            async with aiohttp.ClientSession(timeout=timeout, trust_env=False) as http:
                async with http.ws_connect(socket_url, max_msg_size=MAX_SCREENSHOT_BYTES * 2) as socket:
                    await socket.send_json({'id': command_id, 'method': method, 'params': params})

                    async for message in socket:
                        if message.type != aiohttp.WSMsgType.TEXT:
                            break

                        answer = message.json()

                        if answer.get('id') != command_id:
                            continue

                        if 'error' in answer:
                            raise InvalidStateError('The research browser refused the command', details={'error': answer['error'].get('message')})

                        return answer.get('result') or {}

        except (aiohttp.ClientError, TimeoutError) as error:
            raise InvalidStateError('The research browser does not answer on its DevTools port', details={'error': str(error)}) from error

        raise InvalidStateError('The research browser closed the DevTools connection')
