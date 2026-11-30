"""
`https://phantom/`: the proxy's own HTTPS address, which tells a browser
whether it trusts Phantom's CA (`docs/guides/proxy/certificates.md`).

A CONNECT to `phantom:443` is never forwarded anywhere. The proxy
completes the TLS handshake itself with a certificate for `phantom`
signed by its CA, so the handshake only succeeds in a browser that
trusts the CA, and answers `/ca-check` with a small JSON body the page at
`http://phantom/` reads. Nothing is captured.
"""

import asyncio
import json

from aiohttp import web

from app.core.proxy.handler.base import logger
from app.core.proxy.handler.own_page import OWN_NAME
from app.core.proxy.handler.wire import read_headers, split_request_line


CHECK_PATH = '/ca-check'

ORIGIN = f'http://{OWN_NAME}'


def check_response(path: str) -> bytes:
    """
    The raw response to a request on `https://phantom/`.
    """

    if path.split('?', 1)[0] == CHECK_PATH:
        status, body, kind = '200 OK', json.dumps({'trusted': True}).encode(), 'application/json'
    else:
        status, body, kind = '404 Not Found', b'Open http://phantom/ for the CA certificate.\n', 'text/plain; charset=utf-8'

    head = (
        f'HTTP/1.1 {status}\r\n'
        f'Content-Type: {kind}\r\n'
        f'Content-Length: {len(body)}\r\n'
        f'Access-Control-Allow-Origin: {ORIGIN}\r\n'
        'Cache-Control: no-store\r\n'
        'Connection: close\r\n\r\n'
    )

    return head.encode('latin-1') + body


class OwnTLSMixin:
    """
    Serves `https://phantom/` inside a CONNECT tunnel.
    """

    async def _serve_own_tls(self, request: web.BaseRequest) -> web.StreamResponse:
        """
        Complete the TLS handshake as `phantom` and answer one request.
        A browser that does not trust the CA aborts the handshake, which
        is the answer the check page reads.
        """

        transport = request.transport

        if transport is None:
            return web.Response(status=502, text='Client transport unavailable')

        transport.write(b'HTTP/1.1 200 Connection Established\r\n\r\n')
        await asyncio.sleep(0)

        loop = asyncio.get_running_loop()
        reader = asyncio.StreamReader()
        protocol = asyncio.StreamReaderProtocol(reader)

        try:
            tls = await loop.start_tls(transport, protocol, self._certs.get_context(OWN_NAME), server_side=True, ssl_handshake_timeout=10.0)

        except Exception as error:
            logger.info('CONNECT %s:443 -> the client does not trust the CA (%s)', OWN_NAME, error)
            transport.close()

            return web.Response()

        protocol.connection_made(tls)
        writer = asyncio.StreamWriter(tls, protocol, reader, loop)

        try:
            line = await asyncio.wait_for(reader.readline(), timeout=10.0)

            if line and line != b'\r\n':
                await read_headers(reader)
                _method, target, _version = split_request_line(line)
                writer.write(check_response(target))
                await writer.drain()

        except (ConnectionError, OSError, ValueError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass

        finally:
            try:
                writer.close()

            except Exception:
                pass

        return web.Response()
