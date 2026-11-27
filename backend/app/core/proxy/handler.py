"""
Forward intercepting proxy handler.

Handles three kinds of client requests:

- absolute-form HTTP requests, forwarded with aiohttp;
- CONNECT, answered with a man-in-the-middle TLS tunnel using a certificate
  generated for the requested host, then relayed as HTTP/1.1;
- WebSocket upgrades, tunnelled in both directions.

Every finished HTTP exchange is handed to an optional FlowSink for capture.
The handler has no knowledge of storage or vaults.
"""

import asyncio
import logging
import ssl

from typing import List, Optional, Tuple
from urllib.parse import urlsplit

import aiohttp

from aiohttp import web, ClientSession, ClientTimeout, TCPConnector

from app.core.proxy.capture import BodyBuffer, CapturedExchange, FlowSink, Headers, header_pairs
from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.constants import BUFFER_SIZE, SERVER_SIGNATURE
from app.core.proxy.errors import bad_gateway, gateway_timeout
from app.core.proxy.headers import strip_hop_by_hop
from app.core.proxy.transport import stream_body, is_websocket_upgrade, tunnel


logger = logging.getLogger('ph-proxy.handler')


class ProxyHandler:
    """
    Forward intercepting proxy with MITM TLS support.

    Uses web.Server (raw handler) instead of web.Application routing because
    aiohttp's router strips absolute URIs and cannot handle CONNECT
    authority-form requests.
    """

    def __init__(
        self,
        settings: ProxySettings,
        verbose:  bool = False,
        certs:    Optional[CertManager] = None,
        sink:     Optional[FlowSink] = None,
    ) -> None:
        self._settings = settings
        self._verbose = verbose
        self._certs = certs or CertManager()
        self._sink = sink
        self._session: Optional[ClientSession] = None

        self._ssl_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self._ssl_ctx.check_hostname = False
        self._ssl_ctx.verify_mode = ssl.CERT_NONE

    async def start(self) -> None:
        """
        Create the upstream HTTP session.
        """

        connector = TCPConnector(ssl=False, force_close=True)

        self._session = ClientSession(
            connector       = connector,
            auto_decompress = False,
        )

    async def stop(self) -> None:
        """
        Close the upstream HTTP session.
        """

        if self._session:
            await self._session.close()

    async def handle(self, request: web.BaseRequest) -> web.StreamResponse:
        """
        Dispatch a client request.

        Args:
            request: Raw aiohttp request.

        Returns:
            Response sent to the client.
        """

        if request.method == 'CONNECT':
            return await self._handle_connect(request)

        if is_websocket_upgrade(request):
            return await self._handle_websocket(request)

        return await self._handle_http(request)

    @staticmethod
    def _target_url(request: web.BaseRequest) -> Optional[str]:
        """
        Resolve the upstream URL for a plain (non-CONNECT) proxy request.

        Proxy clients send the absolute form ('GET http://host:port/path').
        aiohttp keeps that URL intact in request.url, but request.host drops
        the port for absolute-form targets, so it must not be used to
        rebuild the URL. Origin-form requests fall back to the Host header.

        Args:
            request: Raw aiohttp request.

        Returns:
            Absolute upstream URL, or None without a usable target.
        """

        raw_target = request._message.path

        if raw_target.startswith(('http://', 'https://')):
            return str(request.url)

        host = request.headers.get('Host')

        if not host:
            return None

        return f'http://{host}{request.path_qs}'

    def _emit(self, exchange: CapturedExchange, error: Optional[str] = None) -> None:
        """
        Finish an exchange and hand it to the sink.

        Args:
            exchange: Captured exchange.
            error: Failure description, if any.
        """

        exchange.finish(error)

        if self._sink is None:
            return

        try:
            self._sink.submit(exchange)

        except Exception:
            logger.exception('Flow sink rejected an exchange')

    def _new_exchange(
        self,
        method:       str,
        url:          str,
        headers:      Headers,
        http_version: Optional[str],
    ) -> CapturedExchange:
        """
        Start capturing an exchange for an absolute URL.

        Args:
            method: HTTP method.
            url: Absolute request URL.
            headers: Request headers.
            http_version: Protocol version string.

        Returns:
            New CapturedExchange.
        """

        parts = urlsplit(url)
        scheme = parts.scheme or 'http'
        default_port = 443 if scheme == 'https' else 80

        return CapturedExchange(
            method           = method.upper(),
            scheme           = scheme,
            host             = (parts.hostname or '').lower(),
            port             = parts.port or default_port,
            path             = parts.path or '/',
            query            = parts.query or None,
            http_version     = http_version,
            request_headers  = headers,
            request          = BodyBuffer(self._settings.body_limit),
            response         = BodyBuffer(self._settings.body_limit),
        )

    async def _handle_http(self, request: web.BaseRequest) -> web.StreamResponse:
        """
        Forward a plain HTTP request upstream and stream the response back.

        Args:
            request: Raw aiohttp request.

        Returns:
            Streamed response.
        """

        target_url = self._target_url(request)

        if target_url is None:
            return web.Response(status=400, text='Missing Host header')

        headers = strip_hop_by_hop(request.headers)
        body = await request.read()

        exchange = self._new_exchange(
            request.method,
            target_url,
            header_pairs(request.headers.items()),
            f'HTTP/{request.version.major}.{request.version.minor}',
        )

        exchange.request.feed(body)

        if self._verbose:
            self._log_headers('>>', f'{request.method} {target_url}', request.headers.items())

        timeout = ClientTimeout(
            connect   = self._settings.connect_timeout,
            sock_read = self._settings.read_timeout,
            total     = self._settings.total_timeout,
        )

        try:
            upstream = await self._session.request(
                method          = request.method,
                url             = target_url,
                headers         = headers,
                data            = body or None,
                timeout         = timeout,
                ssl             = self._ssl_ctx,
                allow_redirects = False,
            )

        except asyncio.TimeoutError:
            logger.info('%s %s -> 504 (timeout)', request.method, target_url)
            self._emit(exchange, 'Upstream timed out')

            return gateway_timeout('Upstream timed out')

        except aiohttp.ClientConnectorError as error:
            reason = error.os_error.strerror if error.os_error and error.os_error.strerror else 'connection failed'

            logger.info('%s %s -> 502 (%s)', request.method, target_url, reason)
            self._emit(exchange, f'Cannot connect to {error.host}:{error.port}: {reason}')

            return bad_gateway('Cannot connect to upstream')

        except Exception as error:
            logger.debug('Upstream error for %s', target_url, exc_info=True)
            self._emit(exchange, f'Upstream error: {error}')

            return bad_gateway()

        logger.info('%s %s -> %d', request.method, target_url, upstream.status)

        if self._verbose:
            self._log_headers('<<', f'HTTP {upstream.status} {upstream.reason}', upstream.headers.items())

        exchange.status_code = upstream.status
        exchange.response_headers = header_pairs(upstream.headers.items())

        response_headers = strip_hop_by_hop(upstream.headers)
        response_headers.pop('Content-Length', None)

        response = web.StreamResponse(
            status  = upstream.status,
            reason  = upstream.reason,
            headers = response_headers,
        )

        response.headers['Server'] = SERVER_SIGNATURE
        error: Optional[str] = None

        try:
            await response.prepare(request)
            await stream_body(upstream, response, tap=exchange.response.feed)

        except Exception as relay_error:
            error = f'Relay interrupted: {relay_error}'

        finally:
            upstream.close()
            self._emit(exchange, error)

        try:
            await response.write_eof()

        except Exception:
            pass

        return response

    async def _handle_connect(self, request: web.BaseRequest) -> web.StreamResponse:
        """
        Terminate TLS for a CONNECT tunnel and relay the decrypted traffic.

        The 200 response is written before the TLS upgrade because the client
        waits for it before sending its ClientHello. `loop.start_tls` wraps the
        existing transport, which works on the Windows proactor loop too.

        Args:
            request: CONNECT request.

        Returns:
            Empty response once the tunnel closes.
        """

        host, port = self._parse_connect_target(request)

        if not host:
            return web.Response(status=400, text='Invalid CONNECT target')

        try:
            upstream_reader, upstream_writer = await asyncio.wait_for(
                asyncio.open_connection(host, port, ssl=self._ssl_ctx, server_hostname=host),
                timeout=self._settings.connect_timeout,
            )

        except (asyncio.TimeoutError, OSError) as error:
            logger.info('CONNECT %s:%d -> 502 (%s)', host, port, error)

            return bad_gateway(f'Cannot connect to {host}:{port}')

        transport = request.transport

        if transport is None:
            upstream_writer.close()

            return bad_gateway('Client transport unavailable')

        transport.write(b'HTTP/1.1 200 Connection Established\r\n\r\n')
        await asyncio.sleep(0)

        mitm_ctx = self._certs.get_context(host)
        protocol = transport.get_protocol()
        loop = asyncio.get_running_loop()

        try:
            tls_transport = await loop.start_tls(
                transport,
                protocol,
                mitm_ctx,
                server_side           = True,
                ssl_handshake_timeout = 10.0,
            )

        except Exception as error:
            logger.info('CONNECT %s:%d -> TLS handshake failed (%s)', host, port, error)
            transport.close()
            upstream_writer.close()

            return web.Response()

        client_reader = asyncio.StreamReader()
        client_protocol = asyncio.StreamReaderProtocol(client_reader)

        tls_transport.set_protocol(client_protocol)
        client_protocol.connection_made(tls_transport)

        client_writer = asyncio.StreamWriter(tls_transport, client_protocol, client_reader, loop)

        logger.info('CONNECT %s:%d -> MITM tunnel established', host, port)

        await self._relay_tls(client_reader, client_writer, upstream_reader, upstream_writer, host, port)

        return web.Response()

    async def _relay_tls(
        self,
        client_reader:   asyncio.StreamReader,
        client_writer:   asyncio.StreamWriter,
        upstream_reader: asyncio.StreamReader,
        upstream_writer: asyncio.StreamWriter,
        host:            str,
        port:            int,
    ) -> None:
        """
        Relay decrypted HTTP/1.1 exchanges until either side closes.

        Args:
            client_reader: Decrypted stream from the client.
            client_writer: Encrypted-to-client writer.
            upstream_reader: Stream from the real server.
            upstream_writer: Writer to the real server.
            host: Tunnel host.
            port: Tunnel port.
        """

        try:
            while True:
                keep_open = await self._relay_one(
                    client_reader,
                    client_writer,
                    upstream_reader,
                    upstream_writer,
                    host,
                    port,
                )

                if not keep_open:
                    break

        except (
            ConnectionError,
            OSError,
            ValueError,
            asyncio.IncompleteReadError,
            asyncio.LimitOverrunError,
            asyncio.CancelledError,
        ):
            pass

        finally:
            for writer in (client_writer, upstream_writer):
                try:
                    writer.close()

                except Exception:
                    pass

    async def _relay_one(
        self,
        client_reader:   asyncio.StreamReader,
        client_writer:   asyncio.StreamWriter,
        upstream_reader: asyncio.StreamReader,
        upstream_writer: asyncio.StreamWriter,
        host:            str,
        port:            int,
    ) -> bool:
        """
        Relay one request/response exchange inside a TLS tunnel.

        Args:
            client_reader: Decrypted stream from the client.
            client_writer: Encrypted-to-client writer.
            upstream_reader: Stream from the real server.
            upstream_writer: Writer to the real server.
            host: Tunnel host.
            port: Tunnel port.

        Returns:
            True if the connection can carry another exchange.
        """

        request_line = await client_reader.readline()

        if not request_line or request_line == b'\r\n':
            return False

        request_headers_raw, request_headers = await self._read_headers(client_reader)
        method, target, version = self._split_request_line(request_line)
        netloc = host if port == 443 else f'{host}:{port}'

        exchange = self._new_exchange(method, f'https://{netloc}{target}', request_headers, version)
        expects_continue = self._header_has(request_headers, 'expect', '100-continue')

        upstream_writer.write(request_line)
        upstream_writer.writelines(request_headers_raw)
        upstream_writer.write(b'\r\n')

        await upstream_writer.drain()

        if not expects_continue:
            await self._relay_request_body(client_reader, upstream_writer, request_headers, exchange)

        if self._verbose:
            self._log_headers('>>', request_line.decode('latin-1').strip(), request_headers)

        while True:
            status_line = await upstream_reader.readline()

            if not status_line:
                self._emit(exchange, 'Upstream closed the connection without a response')

                return False

            response_headers_raw, response_headers = await self._read_headers(upstream_reader)
            status_code = self._status_code(status_line)

            client_writer.write(status_line)
            client_writer.writelines(response_headers_raw)
            client_writer.write(b'\r\n')

            if not 100 <= status_code < 200 or status_code == 101:
                break

            await client_writer.drain()

            if status_code == 100 and expects_continue:
                expects_continue = False
                await self._relay_request_body(client_reader, upstream_writer, request_headers, exchange)

        exchange.status_code = status_code or None
        exchange.response_headers = response_headers

        logger.info('%s %s (via %s) -> %s', method, target, host, status_line.decode('latin-1').strip())

        if self._verbose:
            self._log_headers('<<', status_line.decode('latin-1').strip(), response_headers)

        if status_code == 101:
            await client_writer.drain()
            self._emit(exchange)
            await self._pipe(client_reader, client_writer, upstream_reader, upstream_writer)

            return False

        keep_open = not (
            self._header_has(response_headers, 'connection', 'close')
            or self._header_has(request_headers, 'connection', 'close')
            or expects_continue
        )

        has_body = status_code >= 200 and status_code not in (204, 304) and method != 'HEAD'

        if has_body:
            keep_open = await self._relay_body(upstream_reader, client_writer, response_headers, exchange) and keep_open

        await client_writer.drain()
        self._emit(exchange)

        return keep_open

    async def _relay_body(
        self,
        reader:   asyncio.StreamReader,
        writer:   asyncio.StreamWriter,
        headers:  Headers,
        exchange: CapturedExchange,
    ) -> bool:
        """
        Relay a response body framed by chunked encoding, length or close.

        Args:
            reader: Upstream stream.
            writer: Client writer.
            headers: Response headers.
            exchange: Exchange receiving a copy of the body.

        Returns:
            False if the body was delimited by connection close.
        """

        if self._header_has(headers, 'transfer-encoding', 'chunked'):
            return await self._relay_chunked(reader, writer, exchange.response.feed)

        length = self._content_length(headers, default=-1)

        if length >= 0:
            remaining = length

            while remaining > 0:
                chunk = await reader.read(min(BUFFER_SIZE, remaining))

                if not chunk:
                    raise asyncio.IncompleteReadError(b'', remaining)

                exchange.response.feed(chunk)
                writer.write(chunk)
                remaining -= len(chunk)

            return True

        while True:
            chunk = await reader.read(BUFFER_SIZE)

            if not chunk:
                return False

            exchange.response.feed(chunk)
            writer.write(chunk)

    async def _relay_request_body(
        self,
        reader:   asyncio.StreamReader,
        writer:   asyncio.StreamWriter,
        headers:  Headers,
        exchange: CapturedExchange,
    ) -> None:
        """
        Relay a request body framed by chunked encoding or Content-Length.

        The body is streamed in blocks, so a large upload never has to fit in
        memory; only the capped copy in the exchange is kept.

        Args:
            reader: Decrypted client stream.
            writer: Upstream writer.
            headers: Request headers.
            exchange: Exchange receiving a copy of the body.
        """

        if self._header_has(headers, 'transfer-encoding', 'chunked'):
            await self._relay_chunked(reader, writer, exchange.request.feed)
            await writer.drain()

            return

        remaining = self._content_length(headers)

        while remaining > 0:
            chunk = await reader.read(min(BUFFER_SIZE, remaining))

            if not chunk:
                raise asyncio.IncompleteReadError(b'', remaining)

            exchange.request.feed(chunk)
            writer.write(chunk)
            remaining -= len(chunk)

        await writer.drain()

    async def _relay_chunked(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        tap,
    ) -> bool:
        """
        Relay a chunked body, including trailers, unchanged.

        Args:
            reader: Source stream.
            writer: Destination writer.
            tap: Callback receiving the decoded chunk data.

        Returns:
            True when the body ended cleanly, False on a malformed chunk.
        """

        while True:
            size_line = await reader.readline()
            writer.write(size_line)

            try:
                chunk_size = int(size_line.split(b';', 1)[0].strip(), 16)

            except ValueError:
                return False

            if chunk_size == 0:
                await self._relay_trailers(reader, writer)

                return True

            chunk = await reader.readexactly(chunk_size + 2)
            tap(chunk[:-2])
            writer.write(chunk)

    @staticmethod
    async def _relay_trailers(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """
        Relay the trailer section that ends a chunked body.

        Args:
            reader: Source stream positioned after the last chunk.
            writer: Destination writer.
        """

        while True:
            line = await reader.readline()
            writer.write(line)

            if not line or line == b'\r\n':
                return

    @staticmethod
    async def _pipe(
        client_reader:   asyncio.StreamReader,
        client_writer:   asyncio.StreamWriter,
        upstream_reader: asyncio.StreamReader,
        upstream_writer: asyncio.StreamWriter,
    ) -> None:
        """
        Copy bytes in both directions after a protocol switch (101).

        Args:
            client_reader: Decrypted client stream.
            client_writer: Writer to the client.
            upstream_reader: Upstream stream.
            upstream_writer: Writer to the upstream.
        """

        async def copy(source: asyncio.StreamReader, destination: asyncio.StreamWriter) -> None:
            """
            Forward data until the source closes.
            """

            while True:
                data = await source.read(BUFFER_SIZE)

                if not data:
                    return

                destination.write(data)
                await destination.drain()

        tasks = [
            asyncio.create_task(copy(client_reader, upstream_writer)),
            asyncio.create_task(copy(upstream_reader, client_writer)),
        ]

        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

        for task in tasks:
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _handle_websocket(self, request: web.BaseRequest) -> web.WebSocketResponse:
        """
        Tunnel a WebSocket connection to the upstream server.

        Args:
            request: Upgrade request.

        Returns:
            WebSocket response used for the client side.
        """

        client_ws = web.WebSocketResponse()
        await client_ws.prepare(request)

        target_url = self._target_url(request)

        if target_url is None:
            await client_ws.close()

            return client_ws

        ws_url = target_url.replace('http://', 'ws://').replace('https://', 'wss://')
        headers = strip_hop_by_hop(request.headers)

        try:
            upstream_ws = await self._session.ws_connect(url=ws_url, headers=headers, ssl=self._ssl_ctx)

        except Exception as error:
            logger.info('WebSocket upstream connect failed for %s: %s', ws_url, error)
            await client_ws.close()

            return client_ws

        try:
            await tunnel(client_ws, upstream_ws)

        finally:
            for ws in (upstream_ws, client_ws):
                try:
                    await ws.close()

                except Exception:
                    pass

        return client_ws

    @staticmethod
    async def _read_headers(reader: asyncio.StreamReader) -> Tuple[List[bytes], Headers]:
        """
        Read a header block up to the blank line.

        Args:
            reader: Stream positioned after the start line.

        Returns:
            Raw header lines and parsed (name, value) pairs.
        """

        raw: List[bytes] = []
        parsed: Headers = []

        while True:
            line = await reader.readline()

            if not line or line == b'\r\n':
                return raw, parsed

            raw.append(line)
            name, _, value = line.decode('latin-1').partition(':')
            parsed.append((name.strip(), value.strip()))

    @staticmethod
    def _split_request_line(line: bytes) -> Tuple[str, str, Optional[str]]:
        """
        Split an HTTP request line.

        Args:
            line: Raw request line.

        Returns:
            Method, target and version (version may be None).
        """

        parts = line.decode('latin-1').strip().split(' ')
        method = parts[0] if parts else 'GET'
        target = parts[1] if len(parts) > 1 else '/'
        version = parts[2] if len(parts) > 2 else None

        return method, target, version

    @staticmethod
    def _status_code(line: bytes) -> int:
        """
        Extract the status code from a status line.

        Args:
            line: Raw status line.

        Returns:
            Status code, or 0 if it cannot be parsed.
        """

        try:
            return int(line.decode('latin-1').split(' ', 2)[1])

        except (IndexError, ValueError):
            return 0

    @staticmethod
    def _header_has(headers: Headers, name: str, token: str) -> bool:
        """
        Check whether a header contains a token (case-insensitive).

        Args:
            headers: Parsed headers.
            name: Header name.
            token: Token to look for.

        Returns:
            True if any header with that name contains the token.
        """

        return any(key.lower() == name and token in value.lower() for key, value in headers)

    @staticmethod
    def _content_length(headers: Headers, default: int = 0) -> int:
        """
        Read the Content-Length header.

        Args:
            headers: Parsed headers.
            default: Value when the header is absent or invalid.

        Returns:
            Declared body length.
        """

        for key, value in headers:
            if key.lower() == 'content-length':
                try:
                    return max(0, int(value))

                except ValueError:
                    return default

        return default

    @staticmethod
    def _parse_connect_target(request: web.BaseRequest) -> Tuple[str, int]:
        """
        Parse the authority of a CONNECT request.

        Args:
            request: CONNECT request.

        Returns:
            Host and port (443 when omitted).
        """

        target = request._message.path or request.host or ''
        host, _, port = target.rpartition(':')

        if not host:
            return target.strip('[]'), 443

        try:
            return host.strip('[]'), int(port)

        except ValueError:
            return target, 443

    @staticmethod
    def _log_headers(direction: str, start_line: str, headers) -> None:
        """
        Log a start line and headers in verbose mode.

        Args:
            direction: '>>' for requests, '<<' for responses.
            start_line: Request or status line.
            headers: Header (name, value) pairs.
        """

        lines = [f'  {direction} {start_line}']
        lines.extend(f'  {direction} {name}: {value}' for name, value in headers)
        lines.append(f'  {direction}')

        logger.info('\n'.join(lines))
