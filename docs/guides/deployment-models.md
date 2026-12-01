# Deployment models

Phantom runs in one of two ways today. A managed service is not offered.

| | Workstation | Self-hosted server |
|---|---|---|
| Who it is for | one researcher on their own machine | one researcher or a small team on a server they control |
| How to start | [Getting started](../getting-started.md): Docker Compose or the backend and interface run locally | [Self-hosting](./deploy.md): one installer command |
| Database | SQLite in the data folder | PostgreSQL 16 in a container |
| Address | `http://127.0.0.1:5173`, this machine only | your domain over HTTPS (Caddy), or the server's address with a self-signed certificate |
| Sign-in | none on loopback; an access token when exposed | always the access token |
| Intercepting proxy | `127.0.0.1:8080` | `127.0.0.1:8080` on the server (reach it through SSH), or published with a password |
| Updates | pull the repository, restart | `phantom update` |
| Backups | `python -m scripts.backup` ([Backup](../reference/backup.md)) | `phantom backup` / `phantom restore` |
| Where data lives | your machine | your server; nothing is sent to Phantom's authors |

## Choosing

- **Workstation** when you test from your own machine and want the
  browser, proxy and agents next to each other with nothing exposed.
- **Self-hosted** when you want Phantom reachable from several machines,
  a long-running scan queue, or PostgreSQL. Everything stays on a server
  you control; the installer configures HTTPS, secrets and the firewall.

Both run the same code, the same permissions and the same safety rules:
scope, engagement rules, approvals for agents and the export redaction
policy apply everywhere.

## Managed

There is no hosted Phantom. A managed offering would need what Phantom
does not have yet and does not claim: separate organisations with their
own accounts and roles, isolation between customers across the database,
files, queues, credentials and logs, and an operations team responsible
for the infrastructure. Until those exist, run Phantom yourself.
