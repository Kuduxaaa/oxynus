# Phantom Roadmap

Phantom is a security research workstation: proxy, scanner and findings in one
workspace, organised around **vaults** (one vault per program or engagement).

This file separates what exists from what is planned. Features that are not
built yet live here instead of being shown as working in the UI or README.

---

## Available

### Engines and tooling
- **Signature engine**: YAML templates, parser, validator, DSL, matchers
  (word, regex, status, size, binary, dsl), extractors, multi-step requests,
  batteringram / pitchfork / clusterbomb payload modes.
- **26 built-in templates**: SQLi, XSS, SSTI, XXE, LFI, SSRF, CRLF, RCE,
  403 bypass, open redirect, host header injection, exposures.
- **Crawler**: same-origin link, parameter and form discovery.
- **ph-proxy**: forward proxy with MITM TLS (auto-generated CA), WebSocket
  tunnelling.
- **CLI** (`ph scan`, `ph template list|validate|info`, `ph proxy`).
- **MCP server** for AI agents (scan, crawl, templates, raw HTTP).

### Workstation (foundation milestone)
- REST API and WebSocket realtime channel.
- Vaults as system context, with scope enforced on the backend.
- Targets, findings with triage status, scans with a real lifecycle.
- Signatures stored server-side, validated by the backend parser.
- Proxy capture inside the app with live HTTP history and replay.
- Docker Compose deployment, loopback-only by default.

---

## Known limitations

Found in review and not fixed yet:

- [ ] Scope patterns use shell wildcards; `*example.com` also matches
      `evilexample.com`. Validate patterns on save (only `*.` prefixes).
- [ ] Scope is checked by host name, not by resolved IP; an in-scope name
      that resolves to 127.0.0.1 or 169.254.169.254 is still reachable.
      Planned as an opt-in guard for scans and replay.
- [ ] IPv6 loopback (`[::1]`) is rejected by the trusted-host check.
- [ ] HTTP history renders up to 5000 rows without virtualisation.
- [ ] The backend has no authentication (local, single-user, loopback only).
- [ ] Docker images and the PostgreSQL path are not yet covered by CI.

---

## Planned

### Proxy
- [ ] Intercept: hold, edit, forward and drop requests and responses
- [ ] Match & replace rules
- [ ] Query language for HTTP history filtering
- [ ] Automate / intruder-style fuzzing from a captured request
- [ ] HAR import and export
- [ ] WebSocket message history
- [ ] Upstream proxy and SOCKS support

### Scanning
- [ ] Pause and resume (needs checkpointing in the signature engine)
- [ ] Scheduled and recurring scans
- [ ] Remote scan workers (queue-backed executor)
- [ ] Out-of-band interaction server for blind SSRF / XXE / RCE
- [ ] Authenticated scanning (session handling, macros)

### Reconnaissance modules
Listed in the original README but not implemented yet:
- [ ] Subdomain enumeration (passive + active)
- [ ] DNS resolution and record enumeration
- [ ] Port scanning and service detection
- [ ] Technology fingerprinting
- [ ] JavaScript analysis (endpoints, secrets)
- [ ] API discovery (REST, GraphQL, WebSocket)
- [ ] Asset inventory and change tracking

### Research workflow
- [ ] Notes (per vault and per target, markdown)
- [ ] Workflows: chain engines and modules into reusable pipelines
- [ ] Reporting: export findings to Markdown / PDF / platform formats
- [ ] Bug bounty platform integration (scope import, report submission)
- [ ] Settings screen (proxy, scanner defaults, CA management)

### Platform
- [ ] Authentication and user accounts
- [ ] Multi-user workspaces and roles
- [ ] Plugin system for third-party engines and UI panels
- [ ] Encrypted secrets storage
- [ ] Licensing and editions
- [ ] Desktop packaging
