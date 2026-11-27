# Phantom Framework

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-009688.svg)](https://fastapi.tiangolo.com)
[![Status](https://img.shields.io/badge/status-alpha-orange.svg)](https://github.com/Kuduxaaa/phantom)

> **A modern, extensible security testing framework for bug bounty hunters and penetration testers.**

Phantom is a comprehensive reconnaissance and vulnerability assessment platform designed to streamline the bug bounty workflow. Built with modern async Python, it provides a unified interface for asset discovery, vulnerability detection, and intelligence gathering.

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
Download the interception CA from Settings to inspect HTTPS.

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
cd backend && pip install -r requirements-dev.txt && python -m pytest
```

---

## What works today

- **Vaults** with in/out scope rules, enforced by the backend on target
  creation, scan start, replay and every request an engine sends.
- **HTTP history**: the embedded MITM proxy captures traffic into the active
  vault and streams it to the interface live; inspect requests and responses
  and resend them from the replay tool.
- **Scans** with a real lifecycle (queued, running, completed, failed,
  cancelled), live progress and activity log over WebSocket.
- **Engines**: a crawler that discovers parameters and forms, and the
  signature engine running YAML templates against them. New engines plug
  into a registry.
- **Signatures**: 26 built-in templates plus your own, validated by the
  backend parser and validator.
- **Findings** with evidence and triage status.
- **MCP server** inside the backend with the same tools as the interface
  ([docs/mcp.md](docs/mcp.md)), and the `ph` CLI.

Everything that is not built yet is listed in [ROADMAP.md](ROADMAP.md).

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
│   │   ├── cli/ mcp/      # ph CLI and MCP server
│   ├── migrations/        # Alembic
│   ├── templates/         # built-in signatures
│   └── tests/
└── frontend/              # Vue 3 + Pinia + TypeScript
```

**Stack:** FastAPI, SQLAlchemy 2 (async), Alembic, PostgreSQL (SQLite for
local development), aiohttp proxy with MITM TLS, httpx; Vue 3, Pinia, Vite.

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
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [Playwright](https://playwright.dev/) - Browser automation
- [SQLAlchemy](https://www.sqlalchemy.org/) - Database ORM
- [PyYAML](https://pyyaml.org/) - Template parsing

---

<p align="center">
  <b>Built with 🌿 for the security community</b><br>
  <code>In umbris vigemus 👻</code>
</p>
