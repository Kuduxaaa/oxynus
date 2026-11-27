# ph-proxy: Phantom's intercepting proxy

ph-proxy is the forward HTTP/HTTPS proxy inside Phantom. It decrypts HTTPS
with per-host certificates signed by a local CA, and inside the workstation
it records every exchange into the active vault's HTTP history, where the
Repeater, Comparer, Intercept and MCP tools work from it.

Protocol-level behaviour (HTTP/1.x framing, CONNECT, WebSocket, missing
HTTP/2 and HTTP/3 support) and the full intercept reference live in
[proxy-protocols.md](proxy-protocols.md). This guide covers how the proxy is
run, how it is built and what it stores.

## Two ways to run it

| | Workstation (embedded) | Standalone CLI (`ph proxy`) |
|---|---|---|
| Owner | `ProxyRuntime` (`backend/app/runtime/proxy_runtime.py`) | `run()` in `backend/app/core/proxy/server.py` |
| Started by | `POST /api/v1/proxy/start` (UI, MCP) | `ph proxy` or `make proxy` |
| Capture | Into a vault, persisted as `ProxyFlow` rows | None: requests are only logged |
| Live view | `proxy.flow` events on the realtime channel | Log lines on stdout |
| Intercept | Yes | No |
| Bind address | `PROXY_HOST`/`PROXY_PORT`, overridden by the saved `proxy.listen` setting | `--host`/`--port` |
| CA directory | `PROXY_CA_DIR` (default `~/.ph-proxy`) | `~/.ph-proxy` |
| Upstream TLS | Verified; exceptions in the saved `proxy.tls` setting | Verified; `--insecure`, `--insecure-host`, `--ca-bundle` |

Both default to `127.0.0.1:8080`.

### Inside the workstation

The backend creates one `ProxyRuntime` at startup. It does not start the
listener on its own.

- **Start and stop.** `POST /api/v1/proxy/start` with `{"vault_id": N}`
  binds the listener and sends captured traffic to vault `N`.
  `POST /api/v1/proxy/stop` closes the listener and keeps the history.
  `PUT /api/v1/proxy/vault` sends future traffic to another vault without
  restarting. `GET /api/v1/proxy/status` returns `running`, the address to
  configure in the browser (`host`, `port`), the actual bind address
  (`bind_host`, `bind_port`), `vault_id`, `ca_cert_url`, the last bind
  `error`, `intercepting` and the number of `held` messages.
- **Capture pipeline.** The handler passes each finished exchange to
  `ProxyRuntime.submit()`, which queues it without blocking (queue limit
  10,000; if the queue is full the flow is dropped and a warning is logged).
  A background writer stores up to 100 flows per batch, flags each one
  `in_scope` against the vault's scope rules, and emits `proxy.flow` (a
  `FlowSummary`) for that vault. Status changes are emitted as
  `proxy.status`.
- **Realtime.** Events go over the WebSocket at `/api/v1/ws`. Vault events
  such as `proxy.flow` reach clients subscribed to that vault. `proxy.status`
  and the `intercept.*` events go to every client.
- **Listener settings.** `GET /api/v1/proxy/settings` returns the bind
  `host` and `port`, the offered `interfaces` (`127.0.0.1`, `::1` when
  IPv6 is available, `0.0.0.0`, then the machine's network addresses;
  see `core/proxy/interfaces.py`),
  `configurable` and `exposed`. `PUT /api/v1/proxy/settings` with
  `{"host", "port"}` accepts only an offered address. If the proxy is
  running, it is moved to the new address: held messages are forwarded
  first, and if the new address cannot be bound the previous listener is
  restored and nothing is saved. The value is stored by
  `app/services/setting_service.py` under the `proxy.listen` key
  (`AppSetting`) and takes precedence over `PROXY_HOST`/`PROXY_PORT` on the
  next start.
- **Docker.** When `PROXY_ADVERTISE_HOST` is set (as in
  `docker-compose.yml`), the deployment fixes the bind address:
  `configurable` is false and `PUT /proxy/settings` is rejected. The
  container binds `0.0.0.0:8080`, the compose file publishes it only on the
  host's `127.0.0.1`, and status reports the advertised address.
- **CA download.** `GET /api/v1/proxy/ca.pem` serves the public CA
  certificate as `phantom-ca.pem`.
- **Upstream TLS.** `GET`/`PUT /api/v1/proxy/tls` read and replace the
  upstream certificate policy shared by the proxy, replay and scans
  (`insecure_hosts`, `allow_insecure`, `ca_bundle`; saved under
  `proxy.tls`). The running proxy applies a change to new upstream
  connections at once. See
  [proxy-protocols.md](proxy-protocols.md#upstream-tls-verification).

Related settings in `backend/app/config.py`:

| Setting | Default | Meaning |
|---|---|---|
| `PROXY_HOST` | `127.0.0.1` | Bind interface |
| `PROXY_PORT` | `8080` | Bind port |
| `PROXY_BODY_LIMIT` | `524288` (512 KiB) | Default stored bytes per body (overridden by `max_body_bytes` in `proxy.capture`); also the largest body editable in intercept |
| `PROXY_INTERCEPT_TIMEOUT` | `300` s | Hold time before a message is forwarded unchanged |
| `PROXY_CA_DIR` | `~/.ph-proxy` | CA certificate and key directory |
| `PROXY_ADVERTISE_HOST` / `PROXY_ADVERTISE_PORT` | unset | Address users should configure when it differs from the bind address |

### Standalone CLI

```bash
cd backend
./ph proxy                 # 127.0.0.1:8080
./ph proxy -p 9090         # another port
./ph proxy --host 0.0.0.0  # all interfaces: exposes the proxy to your network
./ph proxy -v              # log full request and response headers
./ph proxy --insecure-host lab.local --insecure-host '*.lab.local'
make proxy                 # from the repo root, same as ph proxy with defaults
```

| Flag | Default | Meaning |
|---|---|---|
| `-p`, `--port` | `8080` | Listening port |
| `--host` | `127.0.0.1` | Interface to bind |
| `-v`, `--verbose` | off | Log request and response headers |
| `--no-color` | off | Disable colored output |
| `--insecure-host HOST` | none | Skip upstream certificate checks for `HOST` or `*.suffix` (repeatable) |
| `-k`, `--insecure` | off | Skip upstream certificate checks for every host |
| `--ca-bundle FILE` | none | Trust the CAs in `FILE` in addition to the system store |

The standalone proxy has no sink and no interceptor: it relays and logs
traffic but stores nothing. Typical log lines:

```
GET http://example.com/ -> 200
CONNECT example.com:443 -> MITM tunnel established
GET /search?q=test (via example.com) -> HTTP/1.1 200 OK
```

To watch what the scanner sends, route a scan through it:

```bash
./ph proxy -v
./ph scan https://target.example --proxy http://127.0.0.1:8080 --ca-bundle ~/.ph-proxy/ca.pem
```

The scanner verifies certificates too, and behind the proxy it sees
Phantom's certificate, so it needs the Phantom CA as a bundle (`ph scan`
takes the same `--insecure`, `--insecure-host` and `--ca-bundle` options).

## Architecture

```
Browser / scanner
      |  HTTP proxy 127.0.0.1:8080
      v
ProxyServer (aiohttp web.Server, raw handler)
      |
ProxyHandler
  |-- absolute-form HTTP --> aiohttp ClientSession --> upstream
  |-- CONNECT -------------> MITM TLS (CertManager) --> UpstreamConnection (TLS)
  |                          HTTP/1.x relayed and parsed by the handler
  |-- WebSocket upgrade ---> transport.tunnel
  |
  |-- Interceptor (optional): hold request / response   -> InterceptRuntime
  '-- FlowSink (optional): CapturedExchange when done   -> ProxyRuntime -> ProxyFlow
```

`core/proxy/` has no knowledge of the database, vaults or the API. The
runtime layer (`app/runtime/`) connects it to storage and the event bus.

### Modules in `backend/app/core/proxy/`

| Module | Purpose |
|---|---|
| `capture.py` | Capture primitives: `BodyBuffer` (size-capped body copy), `CapturedExchange`, and the non-blocking `FlowSink` contract |
| `ca_store.py` | Loads or creates the root CA; writes `ca-key.pem` atomically with mode 0600 in a 0700 directory and tightens older files |
| `certs.py` | `CertManager`: per-host certificates (IPAddress SAN for IP targets, DNSName otherwise) and TLS contexts on the fly |
| `config.py` | `ProxySettings`: bind host and port, upstream timeouts, body limit |
| `constants.py` | Buffer size, timeouts, default host and port, body, decode and hold limits, hop-by-hop header set |
| `content.py` | Removes content codings (gzip, deflate, br, zstd, stacked) and classifies media types for display only, with bounded decoders |
| `errors.py` | Helpers for the proxy's own 400, 502 and 504 responses |
| `framing.py` | HTTP/1.x framing used when relaying inside a CONNECT tunnel and when re-serialising a message edited in intercept |
| `handler/` | `ProxyHandler` (`from app.core.proxy.handler import ProxyHandler`), split by concern: `proxy_handler` (dispatch), `plain` and `plain_hold` (absolute-form HTTP), `connect` (CONNECT, MITM TLS, refusal on upstream TLS failure), `tunnel` and `tunnel_hold` (relay and holds inside a tunnel), `bodies` and `wire` (framing helpers), `websocket` (plain-path relay), `ws_capture` (WebSocket handshake recording and frame parsing in a tunnel), `capture_hooks` (capture and intercept hooks), `base` (shared state) |
| `headers.py` | Strips hop-by-hop headers |
| `intercept.py` | Intercept types: editable request and response messages, decisions, release reasons and the `InterceptQueue` |
| `intercept_rules.py` | Intercept filter rules: pure matching logic that decides which messages are held |
| `interfaces.py` | Lists local addresses the listener may bind to, and tells whether an address is exposed beyond loopback |
| `server.py` | `ProxyServer` lifecycle for embedding, and the blocking `run()` used by the CLI |
| `upstream.py` | Upstream TLS connection of a CONNECT tunnel, reopened when the server closed it while idle |
| `transport/streamer.py` | Streams an upstream response body to the client in 64 KiB chunks, with an optional tap for capture |
| `transport/websocket.py` | Detects WebSocket upgrades and relays messages in both directions on the plain `ws://` path, recording them when a session capture is given ([websocket.md](websocket.md)) |

The upstream certificate policy lives outside the proxy package, in
`backend/app/core/tls/` (`policy.py`, `patterns.py`, `failures.py`),
because replay and the scan client use it too.

## What is captured

Each exchange becomes one `ProxyFlow` row (see [models.md](models.md#proxyflow)).

- **Raw bytes.** Bodies are stored as they crossed the wire after transfer
  framing was removed. Content codings are kept: a gzip response is stored
  gzipped. The stored messages are the ones actually sent, so a request
  edited in intercept is stored with the edit.
- **Body limit.** Each body is stored up to `max_body_bytes` (the
  `proxy.capture` setting, `PROXY_BODY_LIMIT` by default), and all bodies
  in flight share a memory budget. `request_size`/`response_size` record
  the full size seen and `request_truncated`/`response_truncated` are set
  when bytes were discarded.
- **Capture filters and retention.** What is recorded (scope, static
  assets, include/exclude rules), the memory budget, retention limits,
  pruning and storage statistics: [capture.md](capture.md).
- **Headers** are stored as ordered `[name, value]` pairs, so order and
  duplicates (several `Set-Cookie`) are preserved.
- **Metadata.** `mime_type` is the response `Content-Type` without
  parameters. Each flow also stores `duration_ms`, `status_code`, `error`
  (for example a timeout or `Dropped in intercept`), `in_scope`, `source`
  (`proxy` or `replay`), and the `intercepted`/`edited` flags.

### Display decoding

`GET /api/v1/vaults/{vault_id}/flows/{flow_id}` returns the flow with
bodies prepared for display by `present_body()` in `app/runtime/flows.py`.
The stored bytes are never changed.

- Content codings `gzip`, `x-gzip`, `deflate` (zlib or raw), `br` and
  `zstd`, including stacked codings, are removed on a copy capped at
  `DECODE_LIMIT` (8 MiB, `core/proxy/constants.py`). Output beyond the cap
  is cut and `decoded_truncated` is set, so a decompression bomb cannot use
  more memory than that. `br` needs the `brotli` package; `zstd` uses the
  standard library module or the `zstandard` package. If neither is
  available, the body is shown undecoded.
- The media type comes from `Content-Type`, or is sniffed from magic
  numbers when that header is missing. A body is returned as UTF-8 text
  when its type is textual or unknown and it decodes. Otherwise it is
  returned as base64. `kind` is `text`, `image` or `binary`.

### Message viewer

Every request and response view uses the same viewer:

- **Modes**: Pretty, Raw, Headers (a table), Params (query, form and
  top-level JSON fields of a request), Parts (multipart bodies), Hex and
  Preview, offered only where they apply.
- **Reading**: line numbers (a remembered preference), folding of pretty
  JSON and markup with fold all and unfold all, and **Ctrl+F** inside a
  viewer to find text, with case and regular expression options. Find
  searches what the view shows, so masked secrets cannot be found until
  revealed. Regular expressions with nested repetition are refused.
- **Metadata row**: content type, size, the decoding pipeline (for example
  `br → 853.6 KB decoded from 117.3 KB`), truncation and binary flags, and
  image dimensions in Preview.
- Long bodies are virtualized: only visible lines are rendered.

### Body download

`GET /api/v1/vaults/{vault_id}/flows/{flow_id}/body/{request|response}`
returns the stored bytes as an attachment. With `?decoded=true` it returns
the bounded decoded copy instead. Bytes that still carry a content coding
are served as `application/octet-stream`. Every download has
`X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox;
default-src 'none'` and `Cache-Control: no-store`, so captured content
cannot render in the workstation's origin.

Downloads follow the export redaction policy (`GET`/`PUT
/api/v1/settings/redaction`, `export.mode`):

| Mode | Download |
| --- | --- |
| `redact` (default) | Credentials masked. A body that still carries a content coding is served decoded, because coded bytes cannot be masked. `?reveal=true` is refused with 403. |
| `reveal` | The stored bytes. `?reveal=false` masks this one download. |
| `ask` | 409 `conflict` until the request says `?reveal=true` or `?reveal=false`. |

`X-Phantom-Redacted: true|false` tells which one was served.

### HAR import and export

`GET /api/v1/vaults/{vault_id}/flows/export.har` streams the history (with
the history filters or `ids`) as HAR 1.2 under the same export policy as
downloads; `POST /api/v1/vaults/{vault_id}/flows/import` imports a HAR file
(multipart `file`, `dry_run` to preview) as flows with `source = import`.
Limits, mapping and what is not preserved: [har.md](har.md).

### Deleting flows

`DELETE /api/v1/vaults/{vault_id}/flows/{flow_id}` deletes one flow (404
when it is not in that vault). `POST /api/v1/vaults/{vault_id}/flows/delete`
with `{"ids": [...]}` (1 to 1000 ids, repeats dropped) deletes the vault's
flows among them; ids of other vaults and unknown ids are ignored. Both
answer `{deleted, ids}` with the ids actually deleted, ascending.

One transaction removes the flows, their annotations (notes, bookmarks,
tag links), their WebSocket summaries and frames (ON DELETE CASCADE), and
clears `source_flow_id` on Intruder attacks built from a deleted flow (the
attack keeps its template and endpoint). A live WebSocket session whose
flow is deleted stops recording. One `proxy.flows.deleted {vault_id, ids}`
event follows a delete that removed something. `DELETE
/api/v1/vaults/{vault_id}/flows` still clears the whole history
(`proxy.cleared`).

Agents cannot delete chosen flows: flows do not record who created them,
so an agent cannot be limited to its own replays or imports. The MCP tool
`flow_delete` is listed (destructive) but always fails with
`permission_denied`, like a real prune, and replay, intercept edits and
agent attacks cannot reach `/flows/delete` on the workstation's loopback
address.

In the interface, History deletes from the row menu ("Delete", or "Delete
N selected" on a multi-selection), the bulk bar, the Delete or Backspace
key on the selection, and the trash button in the request panel. Every
path asks first in a bar where the bulk bar sits ("Delete 2 requests?
Their tags, notes and WebSocket messages go with them."): Enter deletes,
Esc keeps them, and nothing is deleted without it. There is no undo. The
`proxy.flows.deleted` event, from this window or another, removes the
rows from the history, the selection and the Comparer slots, opens the
next row when the open one was deleted, and refreshes the host counts.

### Replay headers

Replay sends header values as UTF-8 bytes exactly as written, so
non-ASCII values reach the target unchanged. Header names must be ASCII;
anything else is refused with 422 `invalid_value`.

Other history endpoints: `GET /vaults/{id}/flows` (paged, newest first,
filters `in_scope`, `host`, `method`, `status_class`, `search`),
`GET /vaults/{id}/flows/hosts`, `DELETE /vaults/{id}/flows`, and
`POST /vaults/{id}/replay`, which sends a request and records it with
`source = replay`.

## Intercept

Intercept is available only in the workstation. Details are in
[proxy-protocols.md](proxy-protocols.md#intercept).

- **Separate switch.** `PUT /api/v1/proxy/intercept` turns holding on or
  off independently of start and stop. The switch is not persisted and is
  always off after a restart.
- **Options**, saved under `proxy.intercept`: `requests` (default on),
  `responses` (default off), `in_scope_only` (default on).
- **Decisions.** `POST .../intercept/items/{id}/forward` sends the message,
  edited or unchanged. `.../drop` drops it, and the client gets a `502`.
  `POST .../intercept/release` forwards everything that is held.
- **Timeout.** A message nobody decides on is forwarded unchanged after
  `PROXY_INTERCEPT_TIMEOUT` seconds (300 by default).
- **Release on stop.** Stopping or moving the listener, and shutting down,
  forward held messages unchanged first.
- Filter rules (`core/proxy/intercept_rules.py`, `PUT
  /api/v1/proxy/intercept/rules`) further narrow which messages are held.

## Browser and CA setup

1. Start the proxy: open the workstation and press Start in the proxy view,
   or run `ph proxy`.
2. Get the CA certificate: download it from
   `http://127.0.0.1:8000/api/v1/proxy/ca.pem` (Docker:
   `http://127.0.0.1:3000/api/v1/proxy/ca.pem`) or with the
   "Download phantom-ca.pem" link in the proxy settings screen, or use `ca.pem` in the CA directory (`~/.ph-proxy` by
   default). The CA is created on first use. It is a 2048-bit RSA
   certificate named `PhProxy CA`, valid for ten years. Per-host
   certificates are valid for one year.
3. Trust it:
   - **Firefox:** Settings > Privacy & Security > Certificates > View
     Certificates > Authorities > Import, then check "Trust this CA to
     identify websites".
   - **Chrome / Edge:** Settings > Privacy and security > Security >
     Manage certificates > Trusted Root Certification Authorities > Import.
   - **Windows, system-wide:** `certutil -addstore Root phantom-ca.pem`
     (from an elevated prompt).
4. Set the browser's HTTP and HTTPS proxy to the address shown in the
   proxy status, `127.0.0.1:8080` by default.

A dedicated browser profile used only for testing is the safest place to
trust the CA.

## Security notes

- **Loopback by default.** Both modes bind `127.0.0.1` unless told
  otherwise.
- **Exposure.** Binding to `0.0.0.0`, `::` or a LAN address makes the
  proxy reachable by other machines. The proxy has no authentication, so
  anyone who can reach it can relay traffic through it. In the workstation,
  `exposed` in the listener settings reports this so the UI can warn. The
  CLI help states it for `--host`.
- **CA private key.** `ca-key.pem` stays in the CA directory. The API
  serves only `ca.pem`, and no endpoint exports the key
  (`tests/test_proxy_certs.py`). On Linux and macOS the key is written
  atomically with mode 0600 and the directory is kept at 0700; a key or
  directory created by an older version with wider permissions is
  tightened when it is loaded. On Windows POSIX modes do not apply: the
  files inherit the ACL of the CA directory, which under the user profile
  (the default `~/.ph-proxy`) grants access to the user, SYSTEM and
  Administrators. Keep a custom `PROXY_CA_DIR` inside the profile there.
- **The key is not encrypted at rest.** Encrypting it with a key the same
  process holds (an environment variable or a file next to it) would not
  stop anyone who can read the CA directory, and it would break the
  standalone `ph proxy`, which runs without the workstation's settings.
  Anyone who can read the key can impersonate any site to a browser that
  trusts the CA, so protect the CA directory and do not trust the CA in
  your everyday browser profile. An OS keychain is on the roadmap.
- **Upstream TLS is verified by default.** The proxy (CONNECT and
  absolute-form `https://`), replay and scans check upstream certificates
  against the system CA store with hostname checking. A failure is never
  bypassed silently: the client receives `502` with the reason and the
  flow (or scan log) records `Upstream TLS verification failed: ...`.
  Exceptions are explicit configuration only: hosts in `insecure_hosts`,
  the global `allow_insecure` switch, or an extra trusted CA in
  `ca_bundle`. Use them only for targets you are authorized to test.
- **CA created before strict verification support.** CAs created by older
  versions have no Subject Key Identifier. Browsers accept them, but strict
  verifiers (Python 3.13+ clients, OpenSSL 3 `X509_STRICT`) reject leaf
  certificates under such a CA with "Missing Subject Key Identifier". Delete
  the CA directory to regenerate it (and import the new `ca.pem`) if a
  Python client behind the proxy fails this way.
- **Captured data is sensitive.** History stores cookies, tokens and
  bodies in plain form in the database. Clearing a vault's history
  (`DELETE /vaults/{id}/flows`) or deleting the vault removes its flows.
