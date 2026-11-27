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
