# Getting started

Phantom is a local-first security research workstation. It brings an
intercepting proxy, a manual HTTP workspace, a template scanner and
findings triage into one workspace organised around **vaults**: one vault
per program or engagement, with scope enforced by the backend for every
interface. People and AI agents work in the same context, because the web
interface and the built-in MCP server share one service layer.

Everything runs on your machine and listens on `127.0.0.1` only.

::: warning Authorized testing only
Phantom is built for security professionals working on systems they own or
are explicitly allowed to test. Respect program rules and scope, and
practise responsible disclosure.
:::

## Requirements

| Tool | Version | Needed for |
|---|---|---|
| Docker with Compose | recent | the one-command setup |
| Python | 3.12 or newer | the backend and its tests |
| Node.js | 20.19+ or 22.12+ | the interface in local development |

## Run with Docker

```bash
docker compose up --build
```

Open `http://127.0.0.1:3000` and point your browser's proxy at
`127.0.0.1:8080`. To inspect HTTPS, download the interception CA from
**Proxy → Settings** and trust it in the browser you test with.

The compose file starts PostgreSQL, the backend and an nginx frontend.
Only the interface and the intercepting proxy are published, and only on
the loopback interface. Ports and the database password can be overridden
in a `.env` file next to `docker-compose.yml`.

## Run locally

```bash
pip install -r backend/requirements.txt
python run.py              # migrations, API on :8000, UI on :5173
python run.py --help       # ports, --no-frontend, --no-backend, --no-reload
```

`run.py` works on Windows, macOS, Linux and WSL. It applies database
migrations before the API starts, installs frontend packages when needed,
and stops every child process when it exits. Local development uses
SQLite in `backend/phantom.db` unless `DATABASE_URL` says otherwise.

## Connect an agent over MCP

The backend serves an MCP endpoint whose tools do what the interface does,
on the same live workstation: proxy, intercept, history, replay, scans,
findings, signatures and vaults.

Every request needs a personal access token. Create one in
**Settings → Connections → MCP tokens**, choosing the vaults, a grant
preset and an expiry. The token is shown once.

```bash
claude mcp add --transport http phantom http://127.0.0.1:8000/mcp \
  --header "Authorization: Bearer phm_pat_…"
```

With Docker, use `http://127.0.0.1:3000/api/v1/mcp`. For clients that can
only launch a command, `backend/mcp_server.py` is a stdio bridge to the
same endpoint. The [MCP server](./mcp.md) page lists the tools and the
safety model; [agent permissions](./agent-permissions.md) explains grants.

## Run the tests

```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest
cd frontend && npm test
cd frontend && npm run type-check
```

Continuous integration runs the same commands, plus the migration round
trip and the GUI / REST / MCP parity check (`python -m scripts.parity --check`).

## Where to go next

- [Intercepting proxy](./PhProxy_Guide.md): modules, capture, CA setup.
- [Research framework](./research-framework.md): the Research Abstraction
  Layer and how vaults, assets, targets and findings connect.
- [Research notes](./notes.md) and [Report Studio](./reports.md).
- [Status and limitations](./roadmap/status.md): what is built, what is not.
