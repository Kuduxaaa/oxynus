"""
Forward intercepting proxy handler.

Handles three kinds of client requests:

- absolute-form HTTP requests, forwarded with aiohttp;
- CONNECT, answered with a man-in-the-middle TLS tunnel using a certificate
  generated for the requested host, then relayed as HTTP/1.1;
- WebSocket upgrades, tunnelled in both directions.

Every finished HTTP exchange is handed to an optional FlowSink for capture.
The handler has no knowledge of storage or vaults.

With an optional Interceptor, a request can be held before it is sent
upstream and a response before it is returned to the client. Holding reads
the body ahead, up to the body limit; a larger body is held with its first
part only, is not editable and is relayed in its original framing after
the decision. A held exchange suspends only the task relaying its own
connection.
"""

import asyncio
import logging
import ssl

from typing import List, Optional, Tuple
from urllib.parse import urlsplit

import aiohttp

from aiohttp import web, ClientSession, ClientTimeout, TCPConnector
from multidict import CIMultiDict

from app.core.proxy.capture import BodyBuffer, CapturedExchange, FlowSink, Headers, header_pairs
from app.core.proxy.certs import CertManager
from app.core.proxy.config import ProxySettings
from app.core.proxy.constants import BUFFER_SIZE, SERVER_SIGNATURE
from app.core.proxy.errors import bad_gateway, gateway_timeout
from app.core.proxy.framing import (
    BufferedBody,
    Framing,
    allows_body,
    chunk,
    content_length,
    encode_head,
    error_response,
    header_has,
    origin_form,
    reframe_headers,
    request_framing,
    response_framing,
    strip_header,
)
from app.core.proxy.headers import strip_hop_by_hop
from app.core.proxy.intercept import (
    DROPPED,
    Action,
    Decision,
    Direction,
    Interceptor,
    InterceptPlan,
    ReleaseReason,
    RequestMessage,
    ResponseMessage,
)
from app.core.proxy.transport import stream_body, is_websocket_upgrade, tunnel
from app.core.proxy.upstream import UpstreamConnection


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
        settings:    ProxySettings,
        verbose:     bool = False,
        certs:       Optional[CertManager] = None,
        sink:        Optional[FlowSink] = None,
        interceptor: Optional[Interceptor] = None,
    ) -> None:
        self._settings = settings
        self._verbose = verbose
        self._certs = certs or CertManager()
        self._sink = sink
        self._interceptor = interceptor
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

    async def _plan(self, exchange: CapturedExchange, tunnel: bool) -> Optional[InterceptPlan]:
        """
        Ask the interceptor which sides of an exchange are held.

        Args:
            exchange: New exchange.
            tunnel: Whether it runs inside a CONNECT tunnel.

        Returns:
            The plan, or None when nothing is held or no interceptor is set.
        """

        if self._interceptor is None:
            return None

        try:
            return await self._interceptor.plan(exchange.scheme, exchange.host, exchange.port, tunnel)

        except asyncio.CancelledError:
            raise

        except Exception:
            logger.exception('Interceptor failed to plan %s', exchange.url)

            return None

    async def _hold(
        self,
        direction: Direction,
        plan:      InterceptPlan,
        exchange:  CapturedExchange,
        request:   RequestMessage,
        response:  Optional[ResponseMessage] = None,
    ) -> Decision:
        """
        Hold a message and wait for its decision.

        Args:
            direction: Which message is held.
            plan: Plan of the exchange.
            exchange: Exchange flagged as intercepted (and edited).
            request: The request.
            response: The response, for response items.

        Messages the interceptor does not select (filter rules) are
        forwarded unchanged without being held or flagged as intercepted.

        Returns:
            The decision; an interceptor failure forwards unchanged.
        """

        try:
            selected = self._interceptor.selects(direction, plan, request, response)

        except Exception:
            logger.exception('Interceptor failed to select %s; holding it', exchange.url)
            selected = True

        if not selected:
            return Decision(Action.FORWARD, ReleaseReason.FILTERED)

        exchange.intercepted = True

        try:
            decision = await self._interceptor.hold(direction, plan, request, response)

        except asyncio.CancelledError:
            raise

        except Exception:
            logger.exception('Interceptor failed to hold %s', exchange.url)
            decision = Decision(Action.FORWARD, ReleaseReason.RELEASE)

        if decision.edited:
            exchange.edited = True

        return decision

    @staticmethod
    def _apply_request(exchange: CapturedExchange, message: RequestMessage, headers: Headers) -> None:
        """
        Record an edited request as the one that was sent.

        Args:
            exchange: Exchange to update.
            message: Edited request.
            headers: Headers actually sent.
        """

        parts = urlsplit(message.url)
        scheme = parts.scheme or exchange.scheme

        exchange.method = message.method.upper()
        exchange.scheme = scheme
        exchange.host = (parts.hostname or exchange.host).lower()
        exchange.port = parts.port or (443 if scheme == 'https' else 80)
        exchange.path = parts.path or '/'
        exchange.query = parts.query or None
        exchange.request_headers = list(headers)

    @staticmethod
    def _request_message(exchange: CapturedExchange) -> RequestMessage:
        """
        The request of an exchange as it was sent.

        Args:
            exchange: Exchange whose request was relayed.

        Returns:
            RequestMessage with the captured (possibly partial) body.
        """

        return RequestMessage(
            method        = exchange.method,
            url           = exchange.url,
            http_version  = exchange.http_version,
            headers       = list(exchange.request_headers),
            body          = exchange.request.getvalue(),
            body_complete = not exchange.request.truncated,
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

        method = request.method
        headers = strip_hop_by_hop(request.headers)
        body = await request.read()
        version = f'HTTP/{request.version.major}.{request.version.minor}'

        exchange = self._new_exchange(method, target_url, header_pairs(request.headers.items()), version)
        plan = await self._plan(exchange, tunnel=False)

        if plan is not None and plan.requests:
            limit = self._settings.body_limit

            message = RequestMessage(
                method        = method,
                url           = target_url,
                http_version  = version,
                headers       = list(exchange.request_headers),
                body          = body if len(body) <= limit else body[:limit],
                body_complete = len(body) <= limit,
            )

            decision = await self._hold('request', plan, exchange, message)

            if decision.action is Action.DROP:
                exchange.request.feed(body)
                self._emit(exchange, DROPPED)

                return bad_gateway('Request dropped in intercept')

            if decision.message is not None:
                edited = decision.message
                replacement = edited.body if message.body_complete else None
                original = list(exchange.request_headers)

                method = edited.method.upper()
                target_url = edited.url
                body = body if replacement is None else replacement

                headers = strip_hop_by_hop(CIMultiDict(edited.headers))
                headers.popall('Content-Length', None)

                self._apply_request(exchange, edited, reframe_headers(edited.headers, original, replacement))

        exchange.request.feed(body)

        if self._verbose:
            self._log_headers('>>', f'{method} {target_url}', headers.items())

        timeout = ClientTimeout(
            connect   = self._settings.connect_timeout,
            sock_read = self._settings.read_timeout,
            total     = self._settings.total_timeout,
        )

        try:
            upstream = await self._session.request(
                method          = method,
                url             = target_url,
                headers         = headers,
                data            = body or None,
                timeout         = timeout,
                ssl             = self._ssl_ctx,
                allow_redirects = False,
            )

        except asyncio.TimeoutError:
            logger.info('%s %s -> 504 (timeout)', method, target_url)
            self._emit(exchange, 'Upstream timed out')

            return gateway_timeout('Upstream timed out')

        except aiohttp.ClientConnectorError as error:
            reason = error.os_error.strerror if error.os_error and error.os_error.strerror else 'connection failed'

            logger.info('%s %s -> 502 (%s)', method, target_url, reason)
            self._emit(exchange, f'Cannot connect to {error.host}:{error.port}: {reason}')

            return bad_gateway('Cannot connect to upstream')

        except Exception as error:
            logger.debug('Upstream error for %s', target_url, exc_info=True)
            self._emit(exchange, f'Upstream error: {error}')

            return bad_gateway()

        logger.info('%s %s -> %d', method, target_url, upstream.status)

        if self._verbose:
            self._log_headers('<<', f'HTTP {upstream.status} {upstream.reason}', upstream.headers.items())

        exchange.status_code = upstream.status
        exchange.response_headers = header_pairs(upstream.headers.items())

        if plan is not None and plan.responses:
            return await self._forward_held_plain_response(request, upstream, exchange, plan)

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

    async def _forward_held_plain_response(
        self,
        request:  web.BaseRequest,
        upstream: aiohttp.ClientResponse,
        exchange: CapturedExchange,
        plan:     InterceptPlan,
    ) -> web.StreamResponse:
        """
        Hold a plain HTTP response, then return it (edited or not).

        Args:
            request: Client request.
            upstream: Upstream response with unread body.
            exchange: Exchange being captured.
            plan: Plan of the exchange.

        Returns:
            Response sent to the client.
        """

        limit = self._settings.body_limit
        data = bytearray()
        complete = False

        try:
            while len(data) <= limit:
                block = await upstream.content.read(BUFFER_SIZE)

                if not block:
                    complete = True
                    break

                data.extend(block)

        except Exception as read_error:
            upstream.close()
            exchange.response.feed(bytes(data))
            self._emit(exchange, f'Relay interrupted: {read_error}')

            return bad_gateway()

        message = ResponseMessage(
            status_code   = upstream.status,
            reason        = upstream.reason or '',
            http_version  = f'HTTP/{upstream.version.major}.{upstream.version.minor}' if upstream.version else None,
            headers       = list(exchange.response_headers),
            body          = bytes(data),
            body_complete = complete,
        )

        decision = await self._hold('response', plan, exchange, self._request_message(exchange), message)

        if decision.action is Action.DROP:
            upstream.close()
            exchange.response.feed(message.body)
            self._emit(exchange, DROPPED)

            return bad_gateway('Response dropped in intercept')

        sent = decision.message or message
        body = sent.body if complete else message.body

        if decision.message is not None:
            exchange.status_code = sent.status_code
            exchange.response_headers = reframe_headers(sent.headers, message.headers, body if complete else None)

        response_headers = strip_hop_by_hop(CIMultiDict(sent.headers))
        response_headers.popall('Content-Length', None)

        response = web.StreamResponse(
            status  = sent.status_code,
            reason  = sent.reason or None,
            headers = response_headers,
        )

        response.headers['Server'] = SERVER_SIGNATURE
        error: Optional[str] = None

        try:
            await response.prepare(request)

            if body:
                exchange.response.feed(body)
                await response.write(body)

            if not complete:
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
        The stream protocol is handed to `start_tls` itself: a client may send
        its first request together with the end of the handshake, and those
        bytes must not reach aiohttp's protocol.

        Args:
            request: CONNECT request.

        Returns:
            Empty response once the tunnel closes.
        """

        host, port = self._parse_connect_target(request)

        if not host:
            return web.Response(status=400, text='Invalid CONNECT target')

        upstream = UpstreamConnection(host, port, self._ssl_ctx, self._settings.connect_timeout)

        try:
            await upstream.open()

        except (asyncio.TimeoutError, OSError) as error:
            logger.info('CONNECT %s:%d -> 502 (%s)', host, port, error)

            return bad_gateway(f'Cannot connect to {host}:{port}')

        transport = request.transport

        if transport is None:
            upstream.close()

            return bad_gateway('Client transport unavailable')

        transport.write(b'HTTP/1.1 200 Connection Established\r\n\r\n')
        await asyncio.sleep(0)

        mitm_ctx = self._certs.get_context(host)
        loop = asyncio.get_running_loop()

        client_reader = asyncio.StreamReader()
        client_protocol = asyncio.StreamReaderProtocol(client_reader)

        try:
            tls_transport = await loop.start_tls(
                transport,
                client_protocol,
                mitm_ctx,
                server_side           = True,
                ssl_handshake_timeout = 10.0,
            )

        except Exception as error:
            logger.info('CONNECT %s:%d -> TLS handshake failed (%s)', host, port, error)
            transport.close()
            upstream.close()

            return web.Response()

        client_protocol.connection_made(tls_transport)

        client_writer = asyncio.StreamWriter(tls_transport, client_protocol, client_reader, loop)

        logger.info('CONNECT %s:%d -> MITM tunnel established', host, port)

        await self._relay_tls(client_reader, client_writer, upstream)

        return web.Response()

    async def _relay_tls(
        self,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
        upstream:      UpstreamConnection,
    ) -> None:
        """
        Relay decrypted HTTP/1.1 exchanges until either side closes.

        Args:
            client_reader: Decrypted stream from the client.
            client_writer: Encrypted-to-client writer.
            upstream: Connection to the real server.
        """

        try:
            while True:
                keep_open = await self._relay_one(client_reader, client_writer, upstream)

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
            upstream.close()

            try:
                client_writer.close()

            except Exception:
                pass

    async def _relay_one(
        self,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
        upstream:      UpstreamConnection,
    ) -> bool:
        """
        Relay one request/response exchange inside a TLS tunnel.

        Args:
            client_reader: Decrypted stream from the client.
            client_writer: Encrypted-to-client writer.
            upstream: Connection to the real server.

        Returns:
            True if the connection can carry another exchange.
        """

        request_line = await client_reader.readline()

        if not request_line or request_line == b'\r\n':
            return False

        request_headers_raw, request_headers = await self._read_headers(client_reader)
        method, target, version = self._split_request_line(request_line)
        netloc = upstream.host if upstream.port == 443 else f'{upstream.host}:{upstream.port}'

        exchange = self._new_exchange(method, f'https://{netloc}{target}', request_headers, version)
        expects_continue = header_has(request_headers, 'expect', '100-continue')
        plan = await self._plan(exchange, tunnel=True)

        if plan is not None and plan.requests:
            sent = await self._forward_held_request(
                client_reader,
                client_writer,
                upstream,
                request_line,
                request_headers_raw,
                exchange,
                plan,
                expects_continue,
            )

            if sent is None:
                return False

            method, request_headers = sent
            expects_continue = False

        else:
            await upstream.ensure_open()

            upstream.writer.write(request_line)
            upstream.writer.writelines(request_headers_raw)
            upstream.writer.write(b'\r\n')

            await upstream.writer.drain()

            if not expects_continue:
                await self._relay_request_body(client_reader, upstream.writer, request_headers, exchange)

        if self._verbose:
            self._log_headers('>>', request_line.decode('latin-1').strip(), request_headers)

        while True:
            status_line = await upstream.reader.readline()

            if not status_line:
                self._emit(exchange, 'Upstream closed the connection without a response')

                return False

            response_headers_raw, response_headers = await self._read_headers(upstream.reader)
            status_code = self._status_code(status_line)

            if not 100 <= status_code < 200 or status_code == 101:
                break

            client_writer.write(status_line)
            client_writer.writelines(response_headers_raw)
            client_writer.write(b'\r\n')

            await client_writer.drain()

            if status_code == 100 and expects_continue:
                expects_continue = False
                await self._relay_request_body(client_reader, upstream.writer, request_headers, exchange)

        exchange.status_code = status_code or None
        exchange.response_headers = response_headers

        logger.info('%s %s (via %s) -> %s', method, target, upstream.host, status_line.decode('latin-1').strip())

        if self._verbose:
            self._log_headers('<<', status_line.decode('latin-1').strip(), response_headers)

        has_body = allows_body(status_code, method)

        if plan is not None and plan.responses and status_code != 101:
            keep_open = await self._forward_held_response(
                upstream,
                client_writer,
                status_line,
                response_headers_raw,
                method,
                request_headers,
                exchange,
                plan,
                has_body,
            )

            return keep_open and not expects_continue

        client_writer.write(status_line)
        client_writer.writelines(response_headers_raw)
        client_writer.write(b'\r\n')

        if status_code == 101:
            await client_writer.drain()
            self._emit(exchange)
            await self._pipe(client_reader, client_writer, upstream.reader, upstream.writer)

            return False

        keep_open = not (
            header_has(response_headers, 'connection', 'close')
            or header_has(request_headers, 'connection', 'close')
            or expects_continue
        )

        if has_body:
            keep_open = await self._relay_body(upstream.reader, client_writer, response_headers, exchange) and keep_open

        await client_writer.drain()
        self._emit(exchange)

        return keep_open

    async def _forward_held_request(
        self,
        client_reader:    asyncio.StreamReader,
        client_writer:    asyncio.StreamWriter,
        upstream:         UpstreamConnection,
        request_line:     bytes,
        headers_raw:      List[bytes],
        exchange:         CapturedExchange,
        plan:             InterceptPlan,
        expects_continue: bool,
    ) -> Optional[Tuple[str, Headers]]:
        """
        Hold a tunnelled request, then send it (edited or not) upstream.

        A request announcing `Expect: 100-continue` is answered with
        `100 Continue` by the proxy so its body can be held too; the Expect
        header is then not sent upstream. A dropped request is answered
        with 502 and the tunnel is closed.

        Args:
            client_reader: Decrypted stream from the client.
            client_writer: Encrypted-to-client writer.
            upstream: Connection to the real server.
            request_line: Raw request line.
            headers_raw: Raw header lines, parallel to the parsed headers.
            exchange: Exchange being captured.
            plan: Plan of the exchange.
            expects_continue: The client waits for 100 before its body.

        Returns:
            Method and headers that were sent, or None when dropped.
        """

        headers = list(exchange.request_headers)

        if expects_continue:
            client_writer.write(b'HTTP/1.1 100 Continue\r\n\r\n')
            await client_writer.drain()

            headers_raw = [raw for raw, (name, _) in zip(headers_raw, headers) if name.lower() != 'expect']
            headers = strip_header(headers, 'expect')
            exchange.request_headers = headers

        buffered = await self._buffer_body(client_reader, headers, request_framing(headers))

        message = RequestMessage(
            method        = exchange.method,
            url           = exchange.url,
            http_version  = exchange.http_version,
            headers       = list(headers),
            body          = buffered.data,
            body_complete = buffered.complete,
        )

        decision = await self._hold('request', plan, exchange, message)

        if decision.action is Action.DROP:
            exchange.request.feed(buffered.data)
            self._emit(exchange, DROPPED)

            client_writer.write(error_response('Request dropped in intercept'))
            await client_writer.drain()

            return None

        await upstream.ensure_open()

        if decision.message is None:
            upstream.writer.write(request_line)
            upstream.writer.writelines(headers_raw)
            upstream.writer.write(b'\r\n')

            await self._send_body(client_reader, upstream.writer, buffered, None, exchange.request.feed)
            await upstream.writer.drain()

            return message.method, headers

        edited = decision.message
        replacement = edited.body if buffered.complete else None
        sent_headers = reframe_headers(edited.headers, headers, replacement)
        version = edited.http_version or 'HTTP/1.1'

        self._apply_request(exchange, edited, sent_headers)

        upstream.writer.write(encode_head(f'{exchange.method} {origin_form(edited.url)} {version}', sent_headers))

        await self._send_body(client_reader, upstream.writer, buffered, replacement, exchange.request.feed)
        await upstream.writer.drain()

        return exchange.method, sent_headers

    async def _forward_held_response(
        self,
        upstream:        UpstreamConnection,
        client_writer:   asyncio.StreamWriter,
        status_line:     bytes,
        headers_raw:     List[bytes],
        method:          str,
        request_headers: Headers,
        exchange:        CapturedExchange,
        plan:            InterceptPlan,
        has_body:        bool,
    ) -> bool:
        """
        Hold a tunnelled response, then return it (edited or not).

        A dropped response is replaced by a 502 and the tunnel is closed.
        When the edited status forbids a body (204, 304), the body is not
        sent; the connection is then closed unless the upstream body was
        read completely.

        Args:
            upstream: Connection to the real server.
            client_writer: Encrypted-to-client writer.
            status_line: Raw status line.
            headers_raw: Raw response header lines.
            method: Method of the request that was sent.
            request_headers: Headers of the request that was sent.
            exchange: Exchange being captured.
            plan: Plan of the exchange.
            has_body: Whether the upstream response carries a body.

        Returns:
            True if the connection can carry another exchange.
        """

        headers = list(exchange.response_headers)
        buffered = await self._buffer_body(upstream.reader, headers, response_framing(headers, has_body))
        start = status_line.decode('latin-1').strip().split(' ', 2)

        message = ResponseMessage(
            status_code   = exchange.status_code or 0,
            reason        = start[2] if len(start) > 2 else '',
            http_version  = start[0] or None,
            headers       = headers,
            body          = buffered.data,
            body_complete = buffered.complete,
        )

        decision = await self._hold('response', plan, exchange, self._request_message(exchange), message)

        if decision.action is Action.DROP:
            exchange.response.feed(buffered.data)
            self._emit(exchange, DROPPED)

            client_writer.write(error_response('Response dropped in intercept'))
            await client_writer.drain()

            return False

        sends_body = has_body
        replacement: Optional[bytes] = None
        sent_headers = headers

        if decision.message is None:
            client_writer.write(status_line)
            client_writer.writelines(headers_raw)
            client_writer.write(b'\r\n')

        else:
            edited = decision.message
            sends_body = allows_body(edited.status_code, method)
            sent_headers = list(edited.headers)

            if sends_body:
                replacement = edited.body if buffered.complete else None
                sent_headers = reframe_headers(edited.headers, headers, replacement)

            exchange.status_code = edited.status_code
            exchange.response_headers = sent_headers

            start_line = f'{edited.http_version or "HTTP/1.1"} {edited.status_code} {edited.reason}'.rstrip()
            client_writer.write(encode_head(start_line, sent_headers))

        keep_open = not (
            header_has(sent_headers, 'connection', 'close')
            or header_has(request_headers, 'connection', 'close')
        )

        if sends_body:
            keep_open = await self._send_body(
                upstream.reader,
                client_writer,
                buffered,
                replacement,
                exchange.response.feed,
            ) and keep_open

        elif has_body and not (buffered.complete and buffered.framing in ('chunked', 'length')):
            keep_open = False

        await client_writer.drain()
        self._emit(exchange)

        return keep_open

    async def _buffer_body(self, reader: asyncio.StreamReader, headers: Headers, framing: Framing) -> BufferedBody:
        """
        Read a body ahead, up to the body limit, so it can be held.

        Args:
            reader: Stream positioned at the body.
            headers: Message headers.
            framing: How the body is delimited.

        Returns:
            The buffered body; incomplete when it exceeds the limit.

        Raises:
            ValueError: On a malformed chunk size.
            asyncio.IncompleteReadError: If the stream ends early.
        """

        limit = self._settings.body_limit

        if framing == 'chunked':
            data = bytearray()

            while True:
                size_line = await reader.readline()
                chunk_size = int(size_line.split(b';', 1)[0].strip(), 16)

                if chunk_size == 0:
                    trailers = await self._read_trailers(reader)

                    return BufferedBody('chunked', bytes(data), trailers=trailers)

                block = await reader.readexactly(chunk_size + 2)
                data.extend(block[:-2])

                if len(data) > limit:
                    return BufferedBody('chunked', bytes(data), complete=False)

        if framing == 'length':
            length = content_length(headers)
            data = await reader.readexactly(min(length, limit))

            return BufferedBody('length', data, complete=length <= limit, remaining=length - len(data))

        if framing == 'close':
            data = bytearray()

            while len(data) <= limit:
                block = await reader.read(BUFFER_SIZE)

                if not block:
                    return BufferedBody('close', bytes(data))

                data.extend(block)

            return BufferedBody('close', bytes(data), complete=False)

        return BufferedBody('none')

    async def _send_body(
        self,
        reader:      asyncio.StreamReader,
        writer:      asyncio.StreamWriter,
        buffered:    BufferedBody,
        replacement: Optional[bytes],
        tap,
    ) -> bool:
        """
        Send a held body: the replacement, or the buffered part followed by
        the rest of the original body in its original framing.

        Args:
            reader: Stream still holding the unread rest of the body.
            writer: Destination writer.
            buffered: Body read ahead.
            replacement: New body (framed by Content-Length), or None.
            tap: Callback receiving the body bytes that are sent.

        Returns:
            False when the body was delimited by connection close.
        """

        if replacement is not None:
            if replacement:
                tap(replacement)
                writer.write(replacement)

            return True

        if buffered.data:
            tap(buffered.data)
            writer.write(chunk(buffered.data) if buffered.framing == 'chunked' else buffered.data)

        if buffered.framing == 'chunked':
            if not buffered.complete:
                return await self._relay_chunked(reader, writer, tap)

            writer.write(b'0\r\n')
            writer.writelines(buffered.trailers)
            writer.write(b'\r\n')

            return True

        if buffered.framing == 'length':
            await self._relay_length(reader, writer, buffered.remaining, tap)

            return True

        if buffered.framing == 'close':
            while not buffered.complete:
                block = await reader.read(BUFFER_SIZE)

                if not block:
                    break

                tap(block)
                writer.write(block)

            return False

        return True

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

        if header_has(headers, 'transfer-encoding', 'chunked'):
            return await self._relay_chunked(reader, writer, exchange.response.feed)

        length = content_length(headers, default=-1)

        if length >= 0:
            await self._relay_length(reader, writer, length, exchange.response.feed)

            return True

        while True:
            block = await reader.read(BUFFER_SIZE)

            if not block:
                return False

            exchange.response.feed(block)
            writer.write(block)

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

        if header_has(headers, 'transfer-encoding', 'chunked'):
            await self._relay_chunked(reader, writer, exchange.request.feed)
            await writer.drain()

            return

        await self._relay_length(reader, writer, content_length(headers), exchange.request.feed)
        await writer.drain()

    @staticmethod
    async def _relay_length(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, remaining: int, tap) -> None:
        """
        Relay a fixed number of body bytes in blocks.

        Args:
            reader: Source stream.
            writer: Destination writer.
            remaining: Bytes to relay.
            tap: Callback receiving every block.

        Raises:
            asyncio.IncompleteReadError: If the source ends early.
        """

        while remaining > 0:
            block = await reader.read(min(BUFFER_SIZE, remaining))

            if not block:
                raise asyncio.IncompleteReadError(b'', remaining)

            tap(block)
            writer.write(block)
            remaining -= len(block)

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

            block = await reader.readexactly(chunk_size + 2)
            tap(block[:-2])
            writer.write(block)

    @staticmethod
    async def _read_trailers(reader: asyncio.StreamReader) -> List[bytes]:
        """
        Read the trailer section that ends a chunked body.

        Args:
            reader: Source stream positioned after the last chunk.

        Returns:
            Raw trailer lines, without the final blank line.
        """

        trailers: List[bytes] = []

        while True:
            line = await reader.readline()

            if not line or line == b'\r\n':
                return trailers

            trailers.append(line)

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
