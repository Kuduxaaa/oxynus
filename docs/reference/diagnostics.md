# Diagnostics

Settings → Diagnostics shows the state of every part of the running
workstation, read from it when the page opens or on **Check again**.
Nothing is cached or guessed: each check asks the component itself.
**Copy report** puts the whole report on the clipboard as JSON, ready to
paste into a bug report.

| Check | What it reads | States |
|---|---|---|
| Database | A query against the database | ok, failing when it does not answer |
| Schema migrations | The migration the database is at, against the newest one the code ships | ok, failing when the database is behind (run the migrations), warning when the scripts cannot be read |
| File storage | A small file written to the storage root and removed | ok, failing when it cannot be written |
| Disk space | Free and total space on the storage disk | ok, warning under 1 GiB or 5% free |
| Scan workers | Workers alive against those configured, scans queued and running | ok, failing when a worker stopped |
| Background tasks | The Agent Bridge sweeper and the task that removes a deleted vault's files | ok, failing when one stopped |
| Proxy listener | Whether the proxy listens, and its last error | ok, off when stopped on purpose, failing on an error |

The overall state is the worst check; a stopped proxy does not count.

The same report is served at `GET /api/v1/system/diagnostics`. It names
local paths and the platform, so it is for the user only: a request
that comes through an agent transport (a bearer token or MCP headers) is
refused. Agents read `system_info` instead. `GET /api/v1/system/health`
stays a plain liveness probe for the launcher and Docker.
