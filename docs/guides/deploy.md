# Self-hosting

Phantom runs on a Linux server of your own with one command. The
installer sets up everything: Docker when it is missing, PostgreSQL,
the backend, the interface, and Caddy for HTTPS with a certificate for
your domain.

## What you need

- A Linux server (Ubuntu, Debian, Fedora or similar) with root access,
  2 CPU cores and 2 GB of memory or more.
- Ports 80 and 443 reachable from the internet.
- Optionally a domain whose A record points at the server. Without one,
  Phantom answers on the server's address with a certificate it signs
  itself, which the browser asks you to accept once.

## Install

On the server, as root:

```
curl -fsSL https://raw.githubusercontent.com/Kuduxaaa/oxynus/main/deploy/install.sh | sudo bash
```

It asks for the domain, then:

1. installs Docker if it is missing (with Docker's official script, after
   asking);
2. writes the configuration to `/opt/phantom/.env`, readable by root
   only, with a new database password, sign-in token and encryption key;
3. opens ports 80 and 443 in an active `ufw` or `firewalld`;
4. pulls the images and starts Phantom;
5. prints the address and the sign-in token.

Open the address and sign in with the token. For an install without
questions, pass `--domain phantom.example.com --yes`.

Running the installer again keeps the configuration and the data.

::: warning Keep the encryption key
`PHANTOM_CONFIG_KEY` in `/opt/phantom/.env` encrypts the secrets Phantom
stores (provider keys, bug bounty tokens). Keep a copy somewhere safe:
without it those values cannot be read again.
:::

## Managing it

The installer adds a `phantom` command:

| Command | Does |
|---|---|
| `phantom update` | takes a backup, pulls the newest images and restarts |
| `phantom version` | shows the commit the running images were built from, and the one before the last update |
| `phantom rollback [commit]` | runs the images of an earlier commit (the one before the last update by default), after asking |
| `phantom status` | lists the containers and their health |
| `phantom logs` | follows the logs |
| `phantom token` | prints the sign-in token |
| `phantom backup` | saves everything to one archive in `/opt/phantom/backups` |
| `phantom verify <archive>` | checks that an archive is complete and readable, and prints its SHA-256 |
| `phantom restore <archive>` | replaces the current data with an archive's, after asking |
| `phantom uninstall` | removes the containers and keeps the data; `--purge` deletes the data too, after asking |

### Monitoring

- `GET /api/v1/system/health` answers `{"status": "ok"}` without signing
  in; the Docker health check and `phantom status` use it.
- `GET /api/v1/system/metrics` serves Prometheus metrics: build, uptime,
  scan workers and queue, whether the proxy listens, open findings by
  severity, webhook deliveries by status and audit rows waiting for their
  seal. Totals only, nothing about hosts or content. On a server it needs
  the access token:

```yaml
scrape_configs:
  - job_name: phantom
    scheme: https
    metrics_path: /api/v1/system/metrics
    authorization:
      credentials: <the token from phantom token>
    static_configs:
      - targets: ['phantom.example.com']
```

### Tracing

Each API request runs in a W3C Trace Context trace. When the reverse
proxy or a client sends a `traceparent` header, Phantom continues that
trace with a span of its own; otherwise it starts a new one. Every
response carries the `traceparent` of Phantom's span and a
`Server-Timing` header with the time it took, and every log line written
during the request shows the trace ID in brackets, so a request can be
followed from the proxy's access log into Phantom's log. Requests slower
than `TRACE_SLOW_MS` (2000 by default) are logged with their method,
path, status and duration. Traffic Phantom sends to targets never gets a
trace header.

### Upgrades and rollback

`phantom update` takes a backup first, then runs the newest images; the
backend applies new database migrations when it starts. If the new
version misbehaves, `phantom rollback` runs the images of the commit
that was running before. Migrations stay applied: Phantom's migrations
add tables and columns or widen them, so the earlier version keeps working on the newer
schema. If it does not, restore the archive the update made
(`phantom restore /opt/phantom/backups/phantom-<time>.tar.gz`) while the
earlier version runs.

### Backups

`phantom backup` writes one archive holding the PostgreSQL database,
uploaded files, installed plugins, the proxy's certificate authority and
the `.env` with its keys. Treat it like the `.env` itself: whoever holds
it can read every stored secret. The workstation backup
(`python -m scripts.backup`, [Backup](../reference/backup.md)) works only
with SQLite; on a server use this command.

Copy archives off the server, for example with a daily cron entry
followed by `scp` or `rsync` to another machine:

```bash
0 3 * * * /usr/local/bin/phantom backup
```

`phantom restore` works on a fresh server too: run the installer first,
copy the archive over, then restore it. The encryption key and the
sign-in token come from the archive, so stored secrets stay readable;
the domain and the database password stay the new server's.

## The intercepting proxy

On a server the proxy always asks for its password: user `phantom`,
with the password shown in the Listener card of Proxy settings. It
listens on port 8080 of the server itself; from your computer, reach it
through SSH:

```
ssh -L 8080:127.0.0.1:8080 root@your-server
```

and point your browser's proxy at `127.0.0.1:8080` with that user and
password. To publish it instead, install with `--proxy-public` (or set
`PHANTOM_PROXY_BIND=0.0.0.0` in `.env`) and open port 8080 in the
firewall yourself; the password keeps it from relaying for strangers.

### Out-of-band callbacks

To catch blind vulnerabilities, add `PHANTOM_OOB_URL=https://your-domain`
to `/opt/phantom/.env` and run `phantom update`; targets then call back to
`https://your-domain/api/v1/oob/…` ([Out-of-band callbacks](oob.md)).

## What runs

| Service | Role | Published |
|---|---|---|
| `caddy` | HTTPS for the domain, certificates renewed by itself | 80, 443 |
| `frontend` | the interface; forwards `/api` and `/mcp` to the backend | no |
| `backend` | API, scans, proxy, migrations on start | 8080 (proxy, see above) |
| `db` | PostgreSQL 16 | no |

Data lives in Docker volumes: `pgdata` (database), `files` (vault
files), `ca` (the proxy's certificate authority) and `caddy_data`
(certificates). Back them up with the database dump of your choice and
a copy of `.env`.

## Deploying from GitHub

A fork of Phantom, or your own copy, can deploy itself on every push.
After CI passes on `main`, the Deploy workflow builds both images,
pushes them to GitHub Container Registry as
`ghcr.io/<owner>/phantom-backend` and `phantom-frontend` (tagged with
the commit and `latest`), copies the compose files to the server over
SSH, and restarts Phantom on that commit. The server logs in to the
registry with the run's short-lived token and logs out again; no GitHub
credential stays on it.

To set it up:

1. Install Phantom on the server with the installer, and set
   `PHANTOM_IMAGE_OWNER` in `/opt/phantom/.env` to your GitHub name, in
   lowercase.
2. Create a deploy user that may run Docker, and an SSH key pair for it;
   put the public key in its `~/.ssh/authorized_keys` and give it write
   access to `/opt/phantom`.
3. In the repository's settings, under Secrets and variables, Actions:
   - variables `DEPLOY_HOST` (the server), `DEPLOY_USER`, and optionally
     `DEPLOY_PATH` (default `/opt/phantom`) and `DEPLOY_PORT` (default 22);
   - secrets `DEPLOY_SSH_KEY` (the private key) and `DEPLOY_KNOWN_HOSTS`
     (the output of `ssh-keyscan -t ed25519 your-server`, so the workflow
     never trusts an unknown host key).
4. Optionally add protection rules to the `production` environment the
   workflow uses, for example a required reviewer.

Without `DEPLOY_HOST` the workflow only publishes the images. For other
people to install from your images, make both packages public on GitHub
(Package settings, Change visibility).

CI checks the same stack on every change: it builds the images, starts
PostgreSQL, the backend, the interface and Caddy from `deploy/`, and
checks that HTTPS answers, that the API asks for the sign-in token and
works with it, and that the migrations run on PostgreSQL.
