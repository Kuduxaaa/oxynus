# Verification log

What each recent commit delivered and how it was verified. Test counts are
from the run made for that commit.

| Commit | Delivered | Verified by |
|---|---|---|
| `92f8f7b` | Workstation API, realtime, scan runner, proxy capture, scope engine | backend pytest (26 at the time) |
| `fb462bc` | Interface wired to the backend, mock data removed | browser walk-through |
| `77f0555` | `run.py` launcher, Docker Compose | manual launch on Windows and WSL |
| `006ee60` | Kuro shell, Tailwind/shadcn-vue, proxy rework, shared message viewer, timeline | `vue-tsc`, production build, browser |
| `f768853` | Listener settings, body decoding, intercept backend, CONNECT handshake fix | backend pytest: 80 passed |
| `952c330` | Intercept UI, repeater tabs, split detail, settings polish | browser end-to-end intercept edit |
| `bc6787a` | Comparer | browser |
| `7fafb8f` | MCP rebuild (50 tools), REST contract tests | backend pytest: 95 passed |
| `5a51ca1` | Comparer inline diff and masking, resilient reloads, audit fixes | `vue-tsc`, browser |
| `74d4400` | Shared secret masking and export redaction, Vitest suite | Vitest: 39 passed; `vue-tsc` |
| `badadb1` | Intercept filter rules (REST, proxy, MCP, editor) | backend pytest: 152 passed; Vitest: 39 passed; browser end-to-end (skip and hold) |
| `b8933c2` | Upstream TLS verification (proxy, replay, scans; `/proxy/tls`), IP SAN and strict-verifier leaf extensions, private CA key files, https absolute-form no longer downgraded, model fixes (`mark_reported`, `create_hash`, config key, `PAUSED`), proxy handler split into `core/proxy/handler/` | backend pytest: 279 passed (61 new in `test_tls_policy.py`, `test_upstream_tls.py`, `test_upstream_tls_scan.py`, `test_proxy_certs.py`, `test_model_fixes.py`); alembic upgrade/downgrade/upgrade on a temp SQLite DB |
| `a64834b` | Server-side redaction service and shared vectors, user-only MCP/export redaction policies, MCP resources and listen notifications, generated parity matrix | backend pytest: 279 passed (66 new in `test_redaction.py`, `test_redaction_settings.py`, `test_mcp_redaction.py`, `test_mcp_resources.py`, `test_parity.py`); vectors cross-checked against `secrets.ts` under Node; live listen check over HTTP (`docs/mcp-realtime.md`) |
| `30dd4ca` | Selection menu (copy, add/remove/exclude scope for a selected URL, host, wildcard or IP) in every message view and the comparer; CRLF header masking; frontend runs the shared redaction vectors | Vitest: 181 passed (66 shared vectors, 15 selection); `vue-tsc`; browser (selected URL in a response offers its host for scope) |
| `f49d5b1` | Torii favicon (SVG, ICO), app and maskable icons, apple touch icon, social preview, web manifest, page metadata, per-route titles, noindex | `vue-tsc`; browser (all assets served with correct types, title follows the route) |
| `18111f1` | Upstream TLS settings card (exceptions, CA bundle, guarded global switch) and one-click host exception on failed requests | Vitest: 199 passed (18 in `upstreamTls.spec.ts`); `vue-tsc`; parity check clean; browser end-to-end against a local self-signed server (refused, exception added in one click, resend 200), settings restored |
| `373b26e` | Export redaction policy on body downloads (mask by default, ask, reveal; `X-Phantom-Redacted`); replay sends non-ASCII header values as UTF-8 | backend pytest: 284 passed (5 in `test_body_export.py`) |
| `122f25d` | Settings > Privacy (MCP and export policies), download menu that states masked or as captured, proxy tool deep link | Vitest: 200 passed; `vue-tsc`; parity check clean; browser (ask mode: 409 without a choice, masked and captured downloads with one; policy restored) |
| `5e60241` | Payload collections as a shared research resource: global and vault-owned collections (create, rename, duplicate, archive, delete, categories, tags, search), ordered items with provenance and sparse ordering keys, append from a flow selection, batch edit, bulk delete by ids/ranges, explicit normalise, import preview and import (TXT with preset or escaped custom separators, CSV, JSON; encoding detection), streamed TXT/JSON/CSV export, resource limits, events, 16 MCP tools with item redaction, migration `d8a4f6c2e1b3` | backend pytest: 336 passed (52 new in `test_payload_parsing.py`, `test_payload_api.py`, `test_payload_transfer.py`, `test_payload_isolation.py`, `test_mcp_payloads.py`; 20,000-item cursor paging); alembic upgrade/downgrade/upgrade on a temp SQLite DB, `alembic check` clean, PostgreSQL offline SQL reviewed; parity matrix regenerated |
| this commit | Payload library interface: Payloads page (collections, details, virtualized items, bulk actions, inline edit), import panel with live preview, export menu, Add to payloads in every message viewer and the comparer | Vitest: 215 passed (15 in `payloads.spec.ts`); `vue-tsc`; parity check clean; browser: created a collection, pasted import with preview (6 values, 1 empty, 1 duplicate; 4 imported with clean-up), added a selection from a response (stored with flow 729, part response), created a collection from the selection menu, masked selection refused, shift-selected and deleted 2 items, export 200 with 3 items, test collections deleted |
