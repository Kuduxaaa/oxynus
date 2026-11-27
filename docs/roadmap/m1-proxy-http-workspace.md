# M1 — Proxy & HTTP workspace

### PX — Proxy service & capture [P0/P1]

- [ ] Verify HTTP/1.1 and HTTP/2 behavior, connection reuse, streaming and protocol negotiation.
- [ ] Validate HTTP CONNECT, TLS interception, CA installation and certificate errors. — *Progress:* upstream certificate errors are verified and reported (502 + flow error); per-host certificates use an IPAddress SAN for IP targets and pass strict verifiers (`b8933c2`, `tests/test_upstream_tls.py`, `tests/test_proxy_certs.py`); CA installation checks are open.
- [x] Provide configurable listener interface, port, lifecycle and public CA download in Proxy Settings. — persisted, restarts the listener and restores it on bind failure (`f768853`, `952c330`, `tests/test_proxy_settings.py`).
- [x] Keep proxy start/stop distinct from interception enable/disable. — separate switches in API, UI header and MCP (`f768853`, `952c330`).
- [ ] Verify binary capture, multipart bodies, large transfers and compressed responses (gzip, deflate, Brotli, Zstandard). — *Progress:* binary bodies, stacked codings and large chunked/Content-Length bodies are tested (`f768853`); multipart fixtures are open.
- [x] Store original captured bytes separately from decoded/pretty representations; indicate truncation and decoding failures. — raw bytes stored; decoding only for display with `decoded`/`decoded_truncated` flags; raw or decoded download (`f768853`).
- [ ] Verify WebSocket capture including directional frame metadata, binary frames and session history. — *Progress (`48866e8`, backend):* handshake recorded as a flow of kind `websocket` on both relay paths (tunnel: RFC 6455 frames parsed from a copy of the piped bytes, masking, fragmentation, interleaved control frames, permessage-deflate inflated per direction; plain path: upstream handshake first, refused upgrade = 502 + recorded flow, pings and close codes end to end), `ws_sessions` summary and `ws_frames` per message (direction, opcode, sizes, truncation, masked, compressed, close code/reason), per-message body limit, per-session `ws_max_frames`/`ws_max_bytes` settings, shared memory budget, capture filter on the handshake, batched writes, throttled `proxy.ws.frames` and one `proxy.ws.closed`; `GET /flows?kind=websocket`, frame paging/filters/search, single frame, JSON lines export under the export redaction policy; MCP `ws_frames_list`/`ws_frame_get` (redacted, bounded); HAR `_webSocketMessages` export and import; frame bytes in retention stats and pruning; migration `c6d2a8f4e1b9` (`docs/websocket.md`, `test_websocket_*.py`, `test_mcp_websocket.py`). Interface open.
- [ ] Document unsupported transport features; evaluate HTTP/3/QUIC and gRPC compatibility separately. — *Progress:* HTTP/1.1-only behaviour, ALPN, WebSocket relay and no QUIC documented in `docs/proxy-protocols.md` (`f768853`); gRPC evaluation open.
- [x] Add capture inclusion/exclusion settings, bounded buffering, disk limits and retention controls. — *Progress (`15ce3c5`, backend):* `proxy.capture` filter (in-scope only, static asset preset, include/exclude rules with bounded regex, skip counters), `max_body_bytes` setting and a shared in-flight memory budget, global `proxy.retention` policy (per-vault count, body-byte and age limits, annotated flows kept) enforced on a schedule and by `POST /flows/prune` with dry run, `GET /flows/stats`; REST and MCP (read and preview only) (`docs/capture.md`, `test_capture_*.py`, `test_retention_*.py`, `test_mcp_capture.py`); interface open. *Interface (`48866e8`):* Proxy → Settings cards "What gets recorded" (scope, static preset, rules, live counters), "Memory" (body limit and budget with units) and "Storage and retention" (vault statistics, policy, cleanup preview and confirmed cleanup); `captureLimits.spec.ts`.
- [ ] Support per-vault capture assignment, session labels, bookmarks and annotations. — *Progress (`cd904ee`):* backend for bookmarks, notes and vault tags on flows, targets and findings, deleted with their object, REST and MCP (`docs/annotations.md`, `test_annotation_api.py`, `test_annotation_cascade.py`); History interface for bookmarks, tags and notes (`7f20bab`, `annotations.spec.ts`); session labels open.

### HISTORY — Traffic explorer [P1]

- [ ] Virtualized DataTable with server-side filtering, sorting, pagination and live updates. — *Progress (`cd904ee`):* server-side filters (repeated host/method/status class, tag, bookmark, saved view) under keyset pagination, rows carry bookmark and tag ids (`test_history_filters.py`); the history table now queries them with keyset paging and live matching (`7f20bab`, interface).
- [x] Configurable columns, resizing, ordering, hiding, persisted layouts and keyboard navigation. — TanStack table with ↑/↓, R and Shift+R (`006ee60`).
- [ ] Search by host, path, method, status, content type, time, tag and supported message content. — *Progress (`cd904ee`):* tag and bookmark filters on the backend; content type, time and message content open.
- [ ] Saved filters, quick filter presets, multi-selection and batch organizational actions. — *Progress (`cd904ee`):* saved views with a versioned, server-evaluated query and a batch bookmark/tag endpoint for up to 1,000 flows (`test_saved_views.py`, `test_annotation_batch.py`); interface: Save view, pinned views, multi-select with batch bookmark and tag (`7f20bab`).
- [x] Optional in-scope highlighting (off by default); do not conflate visual highlighting with enforcement. (`006ee60`)
- [ ] Host list/tree, host counts, search, expand/collapse, and responsive scrolling. — *Progress:* full host list with counts and scope dot (`006ee60`); search and tree grouping open.
- [ ] Context menu: inspect, bookmark, annotate, copy sanitized URL/cURL, export, associate with finding, compare, and open in the appropriate authorized workspace.
- [ ] HAR import/export with validation, optional sensitive-field redaction and clear limitations. — *Progress (`7f20bab`, backend):* streamed HAR 1.2 export with history filters or ids under the export redaction policy (redact / ask / reveal), truncation marked, 50,000-entry limit; import with dry-run preview, per-entry validation and skip reasons, body-limit truncation, `source = import`, original times, `in_scope_only`, one `proxy.imported` event; MCP `flow_export_har` (MCP policy, bounded) and `flow_import_har`; migration `a7d2c4e6f8b1` (`test_har_*.py`, `test_mcp_har.py`, `docs/har.md`). Interface open.
- [x] Timeline with zoom, time-range filtering, request count, status distribution and latency summaries. — range selection drives the summaries and host table (`006ee60`).

### EDITOR — Universal HTTP message viewer [P1]

- [ ] Reuse one message viewer across History, Intercept, Repeater, Findings, Reports and other modules. — *Progress:* `PMessageView` used by History, Intercept, Repeater and finding evidence (`006ee60`, `952c330`); Reports do not exist yet.
- [x] Clear separation between Request and Response with adjustable split, side-by-side or stacked layout. — segmented switch or split cards with a draggable divider (`952c330`).
- [ ] Raw, Pretty, Headers, Cookies, Params, Hex and safe Preview modes where applicable.
- [ ] Syntax highlighting, line numbers, folding, search, word wrap and copy/export controls.
- [ ] JSON, XML, HTML, form data, multipart and text formatting; do not silently modify original evidence.
- [ ] Image preview, binary metadata, byte size and original-body download with explicit confirmation where sensitive.
- [x] Distinguish editable messages from read-only captured evidence. — captured messages are read-only; Repeater and Intercept use the editor (`952c330`).
- [ ] Show decoding pipeline, original/decoded sizes and any unavailable content.
- [ ] Accessibility, large-body performance and secret-masking regression tests.

### REPEATER — Manual authorized request workspace [P1]

- [ ] Modern multi-tab layout with rename, reorder, duplicate, close/reopen and per-vault persistence. — *Progress (backend, uncommitted):* `repeater_tabs` per vault with dense ordering, rename, reorder, move, duplicate, close (100 kept), reopen and delete; 200 open tabs per vault; REST under `/vaults/{id}/repeater/tabs`, `repeater.updated` events, MCP tools; migration `b2f6c8d4a1e7` (`docs/repeater.md`, `test_repeater_tabs.py`, `test_repeater_isolation.py`). Interface still session-only.
- [ ] Request/response history, timing, cancellation, error states and per-tab settings. — *Progress (backend, uncommitted):* sends through the replay exchange with follow redirects (hops scope-checked), timeout and Content-Length settings; `completed` / `failed` / `cancelled` with duration and error; one send in flight per tab, cancel endpoint; keyset send history, 500 kept per tab; `repeater.sent` events (`test_repeater_send.py`, `test_repeater_history.py`). Interface open.
- [ ] Safe URL, headers, parameters and body editing with consistent serialization.
- [ ] Preserve original captured requests and record edits as separate revisions. — *Progress (backend, uncommitted):* the source flow is never changed; each send stores the exact revision sent (raw, target, settings) and can be restored as the draft; flow delete, prune and clear keep sends with their revision (`test_repeater_history.py`). Interface open.
- [ ] Provide comparison between response versions and notes linked to evidence. — *Progress (backend, uncommitted):* tab notes and per-send notes; each send links its response flow for comparison. Interface and evidence links open.
- [x] Apply the active engagement policy before sending; surface blocked requests without side effects. — replay is scope-checked on the backend; the error is shown in the tab (`92f8f7b`, `952c330`).

### INTERCEPT — Traffic review [P1]

- [x] Implement a clear pending-message queue with actual state synchronization. — backend queue mirrored over `intercept.held/released/updated` events (`f768853`, `952c330`).
- [x] Review, edit, forward or drop authorized intercepted messages with explicit lifecycle feedback. — browser-verified end to end; flows record `intercepted`/`edited` (`f768853`, `952c330`, `tests/test_proxy_intercept.py`).
- [x] Configure interception rules and distinguish request versus response interception. — hold/skip rules on host, method, path, URL, query, header, body, status and type; separate request and response options; bounded regex (`badadb1`, `tests/test_intercept_rules.py`, `tests/test_proxy_intercept_rules.py`, browser-verified).
- [x] Define queue bounds, timeout behavior and safe release/stop behavior. — hold timeout (300 s default), release on disable, stop and shutdown; a client disconnect marks the item `cancelled` (`f768853`).
- [ ] Ensure no queued traffic crosses vault or actor boundaries.
- [ ] Add tests for race conditions, disconnect, cancellation and restart behavior.

**Exit gate:** Test against controlled local fixtures for HTTP/1.1, HTTP/2, binary and compressed bodies, certificate verification and WebSocket behavior. All enabled UI actions have real backend implementations; show explicit unsupported states where applicable.
