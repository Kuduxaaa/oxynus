# Phantom Framework

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-async-009688.svg)](https://fastapi.tiangolo.com)
[![Vue 3](https://img.shields.io/badge/Vue-3-42b883.svg)](https://vuejs.org)
[![Status](https://img.shields.io/badge/status-alpha-orange.svg)](https://github.com/Kuduxaaa/phantom-framework)

> **A local-first security research workstation — and a framework for how
> security research is done.**

Phantom brings an intercepting proxy, a manual HTTP workspace, a template
scanner and findings triage into one workspace organised around **vaults**
(one per program or engagement), with scope enforced by the backend for
every interface. People and AI agents work in the same context: the web
interface and the built-in MCP server share one service layer.

The direction is larger than a toolset: a Research Abstraction Layer where
assets, traffic, tests, evidence and findings are connected objects. See
[docs/research-framework.md](docs/research-framework.md).

---

## Quick Start

Phantom is a security research workstation: an intercepting proxy, a scanner
and findings triage in one place, organised around **vaults** (one vault per
program or engagement). Everything runs on your machine and listens on
127.0.0.1 only.

### Docker

```bash
docker compose up --build
```

Open http://127.0.0.1:3000 and point your browser's proxy at 127.0.0.1:8080.
Download the interception CA from **Proxy → Settings** to inspect HTTPS.

### Local development

```bash
pip install -r backend/requirements.txt
python run.py              # migrations, API on :8000, UI on :5173
python run.py --help       # ports, --no-frontend, --no-backend, --no-reload
```

`run.py` works on Windows, macOS, Linux and WSL, installs frontend packages
when needed, and stops every child process when it exits.

### Scanner CLI

```bash
cd backend

python ph http://target.com                            # all templates
python ph http://target.com -t injection/sql           # one category
python ph http://target.com --severity high --tags sqli,xss
python ph http://target.com -H "Authorization: Bearer TOKEN"
python ph -l targets.txt -o results.json --silent

python ph template list
python ph template validate
python ph proxy                                        # standalone proxy on 127.0.0.1:8080
```

### MCP (AI agents)

The backend serves an MCP endpoint whose tools do everything the interface
does. They run on the same live workstation: proxy, intercept, history,
replay, scans, findings, signatures and vaults.

```bash
claude mcp add --transport http phantom http://127.0.0.1:8000/mcp
# Docker: http://127.0.0.1:3000/api/v1/mcp
```

`backend/mcp_server.py` is a stdio bridge to that endpoint, for clients that
can only launch a command. See [docs/mcp.md](docs/mcp.md) for the tool list
and safety notes.

### Tests

```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest   # API, proxy, intercept, MCP
cd frontend && npm test                                               # Vitest unit tests
cd frontend && npm run type-check
```

---

## What works today

Verified by tests and recorded with commit references in the
[verification log](docs/roadmap/verification-log.md).

**Workspace**
- **Vaults** with in/out scope rules, enforced by the backend on target
  creation, scan start, replay, every request an engine sends and every
  MCP call.
- Realtime updates over WebSocket with reconnect and resync.
- Kuro interface: resizable, collapsible panels; command palette
  (Ctrl/⌘ K); keyboard navigation; self-hosted fonts.

**Proxy & HTTP workspace**
- Embedded MITM proxy (HTTP/1.1, CONNECT/TLS) capturing into the active
  vault; listener interface and port configurable in Proxy → Settings;
  public CA certificate download.
- **History**: virtualized table with sortable, resizable, reorderable and
  hideable columns, filters, host list, right-click actions, optional
  in-scope highlighting.
- **Message viewer** shared by every module: Pretty, Raw, Hex and sandboxed
  Preview with syntax highlighting; original bytes stored untouched,
  gzip/deflate/Brotli/Zstandard decoded for display only (bounded).
- **Intercept**: hold requests and/or responses, edit, forward or drop;
  switch independent of capture; in-scope option; hold/skip filter rules
  with bounded regex; hold timeout.
- **Repeater** with tabs and an editable raw request; **Comparer** with
  inline character diff, ignored headers and folding; **Timeline** with
  zoom and range selection.
- **Secret masking** in every view, log and copy: credential headers,
  cookie values, sensitive parameters and JSON fields, common token
  formats. Reveal is explicit and per view; captured data is never changed.

**Scanning & findings**
- Scans with a real lifecycle (queued, running, completed, failed,
  cancelled), live progress and activity log.
- Engines: a crawler and the signature engine running YAML templates; new
  engines plug into a registry.
- Signatures: 26 built-in templates plus your own, validated by the
  backend parser.
- Findings with evidence and triage status.

**Programmatic access**
- MCP server inside the backend with tools for everything the interface
  does ([docs/mcp.md](docs/mcp.md)); the `ph` CLI for scanning and a
  standalone proxy.

Everything not built yet, and known limitations, are in
[docs/roadmap/status.md](docs/roadmap/status.md) (index: [ROADMAP.md](ROADMAP.md)). Protocol support and limits are in
[docs/proxy-protocols.md](docs/proxy-protocols.md).

---

## Architecture

```
phantom-framework/
├── run.py                 # one-command local launcher
├── docker-compose.yml     # postgres + backend + nginx frontend, loopback only
├── backend/
│   ├── app/
│   │   ├── api/           # REST + WebSocket boundary (thin routers)
│   │   ├── services/      # use cases, transactions, domain events
│   │   ├── repositories/  # queries
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic request/response models
│   │   ├── engines/       # pluggable scan engines (crawler, signature)
│   │   ├── runtime/       # scan runner, embedded proxy, container
│   │   ├── core/          # scope policy, event bus, signature engine, proxy core
│   │   ├── cli/           # ph CLI
│   │   └── mcp/           # MCP server (tools over the same services)
│   ├── migrations/        # Alembic
│   ├── templates/         # built-in signatures
│   └── tests/
├── frontend/
│   └── src/
│       ├── api/           # typed REST client, realtime channel, adapters
│       ├── stores/        # Pinia stores (backend is the source of truth)
│       ├── components/    # atoms, molecules, organisms, ui (shadcn-vue)
│       ├── composables/   # panels, table preferences, flow actions
│       ├── utils/         # HTTP syntax, diff, secret masking (+ tests)
│       └── views/         # pages
└── docs/                  # see docs/README.md; roadmap/ holds the split roadmap
```

**Stack:** FastAPI, SQLAlchemy 2 (async), Alembic, PostgreSQL (SQLite for
local development), aiohttp proxy with MITM TLS, httpx, MCP Python SDK;
Vue 3, Pinia, TypeScript, Vite, Tailwind CSS v4, shadcn-vue (reka-ui),
TanStack Table/Virtual, Motion, Vitest.

**Principles:** the backend is the source of truth (localStorage holds
interface preferences only); no mock or simulated functionality; scope is
checked on the backend for every client; GUI and MCP share one service
layer.

---

## Signature System

Phantom uses a declarative YAML-based [signature system](https://github.com/Kuduxaaa/phantom-framework/blob/main/docs/Template_Development_Guide.md) for vulnerability detection:

```yaml
id: sql-injection-check
name: SQL Injection Detection
severity: critical

metadata:
  cwe: CWE-89
  owasp: A03:2021

requests:
  - method: GET
    path:
      - "/api/users?id={{payload}}"

    attack: batteringram
    payloads:
      payload:
        - "1'"
        - '1"'

    matchers-condition: and
    matchers:
      - type: status
        status:
          - 200

      - type: regex
        regex:
          - "SQL syntax.*MySQL"
          - "Warning.*mysqli"
        condition: or

      # Reject false positives from WAF block pages
      - type: word
        negative: true
        words:
          - "Request Blocked"

    extractors:
      - type: regex
        name: error_message
        regex:
          - "(SQL syntax[^<]+)"
```

**Features:**
- Multi-step request chains with variable extraction
- Variable templating with DSL functions
- Advanced payload fuzzing (Batteringram, Pitchfork, Clusterbomb)
- Response matching (word, regex, status, size, binary, DSL)
- Negative matchers for false positive suppression
- Data extraction (regex, JSON, XPath, KVal, DSL)
- `stop-at-first-match` for scan efficiency

See [Template Development Guide](https://github.com/Kuduxaaa/phantom-framework/blob/main/docs/Template_Development_Guide.md) for detailed documentation.

---

## Roadmap

See [ROADMAP.md](ROADMAP.md).

---

## Contributing

Contributions are welcome! This project is in early development, and we're building the foundation together.

**Ways to contribute:**
- Report bugs and request features via Issues
- Submit pull requests for bug fixes or new features
- Improve documentation
- Share detection templates
- Test on different environments

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Disclaimer

**For Educational and Authorized Testing Only**

This tool is designed for security professionals, penetration testers, and bug bounty hunters conducting authorized security assessments. Users are solely responsible for complying with applicable laws and regulations.

**Usage Rules:**
- Only test systems you own or have explicit permission to test
- Respect bug bounty program rules and scope
- Never use for malicious purposes
- Always practice responsible disclosure

The authors and contributors are not responsible for misuse or damage caused by this tool.

---

## Contact

- **Issues**: [GitHub Issues](https://github.com/Kuduxaaa/phantom-framework/issues)
- **Discussions**: [GitHub Discussions](https://github.com/Kuduxaaa/phantom-framework/discussions)

---

## Acknowledgments

Inspired by industry-leading tools:
- [Nuclei](https://github.com/projectdiscovery/nuclei) - Template system design
- [Amass](https://github.com/owasp-amass/amass) - Asset discovery methodology
- [Burp Suite](https://portswigger.net/burp) - Attack pattern concepts

Built with amazing open-source technologies:
- [FastAPI](https://fastapi.tiangolo.com/) - Web framework
- [SQLAlchemy](https://www.sqlalchemy.org/) - Database ORM
- [aiohttp](https://docs.aiohttp.org/) - Proxy server
- [Vue](https://vuejs.org/) and [reka-ui](https://reka-ui.com/) - Interface
- [PyYAML](https://pyyaml.org/) - Template parsing

---

<p align="center">
  <b>Built with 🌿 for the security community</b><br>
  <code>In umbris vigemus 👻</code>
</p>
