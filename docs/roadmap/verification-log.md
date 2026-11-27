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
| uncommitted | Upstream TLS verification (proxy, replay, scans; `/proxy/tls`), IP SAN and strict-verifier leaf extensions, private CA key files, https absolute-form no longer downgraded, model fixes (`mark_reported`, `create_hash`, config key, `PAUSED`), proxy handler split into `core/proxy/handler/` | backend pytest: 279 passed (61 new in `test_tls_policy.py`, `test_upstream_tls.py`, `test_upstream_tls_scan.py`, `test_proxy_certs.py`, `test_model_fixes.py`); alembic upgrade/downgrade/upgrade on a temp SQLite DB |
| uncommitted | Server-side redaction service and shared vectors, user-only MCP/export redaction policies, MCP resources and listen notifications, generated parity matrix | backend pytest: 279 passed (66 new in `test_redaction.py`, `test_redaction_settings.py`, `test_mcp_redaction.py`, `test_mcp_resources.py`, `test_parity.py`); vectors cross-checked against `secrets.ts` under Node; live listen check over HTTP (`docs/mcp-realtime.md`) |
