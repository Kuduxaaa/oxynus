# Proxy protocol support

What the embedded intercepting proxy handles today, taken from
`backend/app/core/proxy/handler.py`, `certs.py`, `server.py` and
`transport/`. Each section ends with what adding the missing support
would take.

## Listener

- One TCP listener, `aiohttp.web.Server` (a raw handler, not the aiohttp
  router). It parses HTTP/1.0 and HTTP/1.1 only.
- No HTTP/2 on the listener itself: no h2c upgrade and no prior-knowledge
  HTTP/2.
- The bind address and port come from `PROXY_HOST`/`PROXY_PORT` or the
  saved `proxy.listen` setting (`PUT /api/v1/proxy/settings`).

## Plain HTTP (`GET http://host/...`)

- Absolute-form requests are forwarded with an `aiohttp.ClientSession`
  (`auto_decompress=False`, `force_close=True`, so upstream connections are
  not reused). Origin-form requests fall back to the `Host` header.
- Hop-by-hop headers are removed in both directions. The response is
  streamed back in 64 KiB chunks; `Content-Length` is dropped and aiohttp
  re-frames the response for the client.
- Connect, read and total timeouts from `ProxySettings` apply.

## HTTPS (`CONNECT host:port`)

- The proxy first opens a TLS connection to `host:port` (any port), then
  answers `200 Connection Established` and terminates the client's TLS with
  a per-host certificate signed by the Phantom CA (TLS 1.2 minimum).
- Because the upstream side is always TLS, a CONNECT to a service that does
  not speak TLS fails.
- The upstream certificate is not verified (`CERT_NONE`, no hostname check).
  The plain HTTP path and the replay tool (`httpx`, `verify=False`) do not
  verify upstream certificates either.
- Only the CONNECT connect timeout applies; reads inside the tunnel have
  no timeout.
- If the server closed the upstream connection while the tunnel was idle
  (for example while a request was held in intercept), it is reopened
  before the next request is written.
- Decrypted traffic is relayed as HTTP/1.x text, parsed by the handler:
  request line and headers, bodies framed by `Transfer-Encoding: chunked`
  or `Content-Length`, responses also by connection close. Keep-alive,
  `Expect: 100-continue` and other 1xx responses are handled. Trailers are
  relayed but not captured.

### ALPN and HTTP/2

- Neither the client-facing MITM context (`CertManager._build_context`) nor
  the upstream context calls `set_alpn_protocols`, so no ALPN protocol is
  negotiated on either side.
- Clients therefore fall back to HTTP/1.1 inside the tunnel, and the
  upstream connection is HTTP/1.1 too. Services that require HTTP/2 (for
  example gRPC) do not work through the proxy.
- Needed for HTTP/2: offer `h2` and `http/1.1` via ALPN on the MITM
  context, negotiate ALPN upstream, and add an HTTP/2 frame codec (such as
  the `h2` package) on both sides that maps each stream to a captured
  exchange, including HPACK headers, flow control and server push refusal.

## WebSocket

- `ws://` through the plain proxy: the upgrade is answered by aiohttp and
  a second connection is opened upstream with `ws_connect`. Messages
  (text, binary, ping, pong) are forwarded until either side closes.
  Nothing is captured, not even the handshake.
- `wss://` inside a CONNECT tunnel: the upgrade request and its `101`
  response are captured as an ordinary exchange. After that, bytes are
  piped in both directions without parsing, so frames are not captured.
- Needed for frame capture: parse RFC 6455 frames in the tunnel pipe (or
  relay at message level as the plain path does), store messages in their
  own table linked to the handshake flow, and emit them on the realtime
  bus; also record the handshake on the plain `ws://` path.

## HTTP/3 and QUIC

- Not supported. The listener is TCP only and nothing handles UDP, so
  QUIC cannot pass through the proxy. `Alt-Svc` response headers are
  relayed unchanged.
- Needed: a QUIC and HTTP/3 stack (such as `aioquic`), a UDP listener, a
  way for clients to send QUIC to a proxy (CONNECT-UDP / MASQUE, RFC 9298),
  and the same per-host certificate interception on QUIC's TLS 1.3
  handshake. A cheaper step is stripping `Alt-Svc` so clients keep using
  TCP.

## Capture and storage

- Request and response bodies are stored as seen on the wire after
  transfer framing is removed: content codings (gzip, br, ...) are kept,
  up to `PROXY_BODY_LIMIT` bytes per body (the full size is recorded).
- Replayed requests are stored the same way (`httpx` `aiter_raw()`), with
  the original response headers.
- Content codings are removed only for display, by bounded decoders capped
  at `DECODE_LIMIT` (8 MiB): gzip, x-gzip, deflate (zlib or raw), br and
  zstd, including stacked codings such as `gzip, br`.

## Intercept

Interception is a switch separate from starting and stopping the proxy
(`GET`/`PUT /api/v1/proxy/intercept`). The proxy runs with it off by
default, and the switch is never persisted: it is off after a restart.
The options are persisted under the `proxy.intercept` setting:

- `requests` (default on): hold a request before it is sent upstream;
- `responses` (default off): hold a response before it reaches the client;
- `in_scope_only` (default on): hold only hosts in the capture vault's
  scope. The scope is read for every exchange while the switch is on.

What is held:

- Plain HTTP requests (`GET http://...`) and every request inside a
  CONNECT tunnel, and their final responses. 1xx and `101 Switching
  Protocols` responses are never held; the plain `ws://` path and frames
  after a `101` are not intercepted.
- A held exchange suspends only the task relaying its connection; other
  connections keep flowing. Each held message waits on its own future in
  the `InterceptQueue` (`app/core/proxy/intercept.py`).
- A tunnelled request with `Expect: 100-continue` is answered with
  `100 Continue` by the proxy so its body can be held; the `Expect`
  header is then not sent upstream.

Bodies:

- A body is read ahead before the message is held, up to
  `PROXY_BODY_LIMIT` (512 KiB by default). Such a body can be edited.
- A larger body is held with its first part only. It is shown truncated,
  cannot be edited (an edit with `body` is rejected with 422), and is
  relayed in its original framing after the decision, so the start line
  and headers can still be changed.
- Bodies are held and edited as raw bytes: content codings (gzip, br, ...)
  are kept. `raw_body` in the item detail is exactly what will be sent;
  `body` is the display form with codings removed.

Edits (`POST /api/v1/proxy/intercept/items/{id}/forward`):

- Requests: `method`, `url`, `headers`, `body`; responses: `status_code`,
  `reason`, `headers`, `body`. `headers` replaces the whole list (order and
  duplicates kept). `body_encoding` is `utf-8` or `base64`.
- Content-Length and Transfer-Encoding are always recomputed: a replaced
  body is sent with a new Content-Length and without chunked encoding; a
  body that could not be buffered keeps its original framing headers.
- Inside an HTTPS tunnel the upstream connection is already open, so the
  URL may only change its path and query. On the plain path the URL may
  point anywhere; the edited host is recorded in history.
- An edit identical to the held message counts as unchanged.

Decisions and releases:

- `forward` (edited or not), `drop`, and `POST .../intercept/release`
  (forward everything unchanged). Turning the switch off, or turning off
  the option that held a message, forwards it unchanged.
- A dropped request never reaches the server; a dropped response never
  reaches the client. The client receives `502` (inside a tunnel the
  connection is closed after it) and the flow is recorded with
  `error = "Dropped in intercept"`.
- A message nobody decides on is forwarded unchanged after
  `PROXY_INTERCEPT_TIMEOUT` seconds (300 by default); the
  `intercept.released` event then has `reason = "timeout"`. Clients may
  give up earlier on their own timeouts.
- Stopping or moving the listener and shutting the application down
  forward held messages unchanged first (`reason = "stopped"`). A message
  whose client disconnected is released with `reason = "cancelled"`.
- Deciding on a released message returns 409; unknown ids return 404.
- On the plain path, the upstream total timeout (300 s) still runs while a
  response is held, so a response body larger than the body limit may be
  cut if it is held for longer.

History: the stored flow is what was actually sent. `intercepted` marks a
flow with a held side, `edited` a flow whose held side was changed.

Realtime (global events; the capture vault is in the payload):
`intercept.held` (item summary), `intercept.released` (`id`, `direction`,
`decision`, `reason`, `edited`), `intercept.updated` (switch, options and
rules). `proxy.status` also carries `intercepting` and `held`.

### Filter rules

Rules decide what is held, on top of the switch, the direction options and
the in-scope option. An item is held only if it matches no enabled **Skip**
(exclude) rule and, when any enabled **Hold** (include) rule targets its
direction, at least one of them.

- Fields: `host`, `method`, `path`, `url`, `query` (from the request line;
  for a response, from the request that produced it), `header` (named),
  `body`, and for responses only `status` and `mime` (Content-Type without
  parameters).
- Operators: `equals`, `contains`, `starts_with`, `ends_with`, `wildcard`
  (fnmatch, whole value, case-insensitive), `regex` (search; anchor with
  `^`/`$`); `negate` inverts the result (a negated header rule matches when
  the header is absent).
- Case: host, method, header names and type ignore case; path, URL, query,
  header values, body and status are case-sensitive.
- Body rules see the held body only (at most `PROXY_BODY_LIMIT`), decoded as
  UTF-8 with replacement; compressed bodies are not decoded for matching.
- Regex is bounded: patterns are compiled when saved, values are capped at
  512 characters, regex and wildcard see the first 64 KiB of a value, and
  each regex search stops after 50 ms (counted as no match). Plain operators
  see the whole value.
- At most 200 rules, saved as one ordered list (`PUT
  /api/v1/proxy/intercept/rules` with `{"rules": [...]}`); invalid rules are
  rejected with the rule index and field. Changing rules releases held
  items the new rules no longer select.
- `POST /api/v1/proxy/intercept/rules/test` evaluates a sample message
  against given or saved rules without saving anything.

Not yet: match-and-replace rules.
