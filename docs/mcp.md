# Phantom MCP server

Phantom's MCP server is part of the backend. It is served at `/mcp` by the
same process as the REST API, and its tools call the same services, database,
event bus, proxy, intercept queue and scan runner the interface uses. When an
agent starts the proxy, forwards a held request, starts a scan or triages a
finding, the change shows up in the open interface right away, and the reverse
is true too. The tools cover everything the REST API (and so the UI) can do,
with the same scope enforcement and the same error codes.

## Connect

Start the backend first (`python run.py`, or `docker compose up`).

| Setup | URL |
|---|---|
| Local (`run.py`, uvicorn on :8000) | `http://127.0.0.1:8000/mcp` |
| Docker (through the UI's nginx on :3000) | `http://127.0.0.1:3000/api/v1/mcp` |

`/api/v1/mcp` is the same endpoint under the API prefix. It exists for
deployments that only forward `/api/`.

Claude Code:

```bash
claude mcp add --transport http phantom http://127.0.0.1:8000/mcp
# Docker
claude mcp add --transport http phantom http://127.0.0.1:3000/api/v1/mcp
```

Any client that supports Streamable HTTP takes the same URL, for example:

```json
{ "mcpServers": { "phantom": { "type": "http", "url": "http://127.0.0.1:8000/mcp" } } }
```

Clients that can only launch a local command can use the stdio bridge. It
relays stdio to the running backend and has no tools of its own:

```json
{
  "mcpServers": {
    "phantom": {
      "command": "python",
      "args": ["/absolute/path/to/phantom-framework/backend/mcp_server.py", "http://127.0.0.1:8000/mcp"]
    }
  }
}
```

The URL argument is optional. Without it the bridge reads `$PHANTOM_MCP_URL`,
then falls back to `http://127.0.0.1:8000/mcp`. If the backend is not running,
the bridge exits with an error.

Transport details: stateless Streamable HTTP with JSON responses. Clients
never have to re-establish a session, even after a backend restart.

## Tools

Results are compact JSON and use the REST API's schemas. A failed call returns
`isError: true` and the REST error body:
`{"error": {"code", "message", "details"}}`. The codes are `not_found`,
`conflict`, `invalid_state`, `invalid_value`, `out_of_scope`,
`signature_invalid` and `unavailable`. Every tool also carries hints:
read-only, destructive, idempotent, and open-world (sends traffic to targets).

### System
- `system_info`: version, scan engines and live proxy status.

### Vaults and targets
- `vault_list`, `vault_get`: vaults with scope rules and statistics.
- `vault_create`: create a vault. The default scope is the domain plus its
  subdomains.
- `vault_update`: change name, platform, domain, program URL, or the
  `scope_in` / `scope_out` lists (each list is replaced as a whole; a list
  you leave out is kept).
- `vault_delete`: delete a vault and all of its data.
- `target_list` (filters `status`, `search`), `target_get`.
- `target_create`: checked against the scope, so it can fail with
  `out_of_scope` or `conflict`.
- `target_update`, `target_delete`.

### Findings
- `finding_list` (filters: `severity[]`, `status[]`, `target_id`, `search`),
  `finding_get`.
- `finding_create`: record a finding manually.
- `finding_update`: change status, severity, title, description, PoC,
  remediation or bounty.
- `finding_delete`.

### Scans
- `engine_list`: the engines available for a scan pipeline.
- `scan_list` (filters `target_id`, `status`).
- `scan_start`: queue a scan. The start URL must be in scope; `config` is
  the REST `ScanConfig`.
- `scan_get`: status and live progress.
- `scan_logs`: the last N log lines.
- `scan_cancel`, `scan_delete`.

### Signatures
- `signature_list` (filters: `search`, `category`, `source`, `active`),
  `signature_get` (includes the YAML).
- `signature_validate`: check a template with the backend engine without
  saving it.
- `signature_create`, `signature_update`: user signatures only.
- `signature_set_active`: enable or disable any signature, built-in or user.
- `signature_delete`: user signatures only. Built-in signatures are
  read-only.

### Proxy and HTTP history
- `proxy_status`, `proxy_start` (capture vault), `proxy_stop`,
  `proxy_set_vault`.
- `proxy_settings_get`, `proxy_settings_update`: listener host and port.
- `proxy_ca_certificate`: subject, validity, fingerprint, and the PEM if you
  ask for it. Only the public part is returned.
- `flow_list`: every history filter (`in_scope`, `host`, `method`,
  `status_class`, `search`), paged with the `before_id` cursor; the result
  includes `next_before_id`.
- `flow_hosts`.
- `flow_get`: headers, plus bodies with content codings removed for display.
  Bodies are flagged `clipped` when cut to `max_body_chars`.
- `flow_body`: the exact stored bytes, raw or decoded, as base64 slices of up
  to 1 MiB (`offset`, `more`).
- `flow_replay`: send a request (Repeater). The host must be in scope, and
  the request is recorded in history.
- `flow_clear`: delete the vault's history.

### Intercept
- `intercept_get`: the switch, options and held messages.
- `intercept_update`: `enabled`, `requests`, `responses`, `in_scope_only`.
- `intercept_list`: the held messages.
- `intercept_get_item`: one held message with headers, display body and the
  editable `raw_body`.
- `intercept_forward`: forward a message unchanged, or with edits to
  method/URL (requests), status/reason (responses), headers, or body (UTF-8
  or base64).
- `intercept_drop`: the client receives a 502.
- `intercept_release_all`.
- `intercept_rules_get`: the ordered filter rules.
- `intercept_rules_set`: replace the rule list (same validation as REST).
- `intercept_rules_test`: evaluate a sample message against given or saved
  rules; nothing is saved.

## Safety

- **Loopback only.** The backend binds to 127.0.0.1 and the endpoint has no
  authentication, the same as the REST API. Do not expose port 8000.
- **Browsers cannot drive it.** The endpoint sits behind the trusted-host
  check, which guards against DNS rebinding. An origin guard covers every
  HTTP method, GET included, and refuses any foreign `Origin` header and any
  `Sec-Fetch-Site: cross-site` request. POST must be `application/json`. MCP
  clients send no `Origin` header and are accepted.
- **Scope is enforced server-side, exactly as for the UI.** That covers
  targets, scan start URLs, every request a scan engine sends, and replays.
  Capture records every host but flags each flow `in_scope`.
- **Destructive tools are flagged.** `vault_delete`, `target_delete`,
  `finding_delete`, `scan_delete`, `signature_delete`, `flow_clear` and
  `intercept_drop` carry `destructiveHint`. Clients that confirm such calls
  will ask you first.
- `proxy_settings_update` can bind the proxy to a LAN address. The result
  then reports `exposed: true`: anyone who can reach that address can relay
  traffic through the proxy.
- Only test systems you are authorised to test.
