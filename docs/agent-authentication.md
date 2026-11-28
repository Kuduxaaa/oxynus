# Agent authentication

Status: **design** (Phase A of the Agent Bridge and Vault Files work).
Sections move to "implemented" with commit references as each slice lands.

## Where Phantom starts from

Until this work Phantom had no authentication. MCP, REST and the realtime
WebSocket were protected only by binding to loopback, a Host allow-list
(`api/trusted_hosts.py`, against DNS rebinding) and an Origin check
(`api/security.py`; every MCP method is origin-checked in `mcp/server.py`).
Whether a call came from an agent was one boolean context variable
(`core/redaction/channel.py`) set by the MCP toolkit, read by about 18
service call sites that refuse user-only actions (policy writes, flow
delete and clear, real prune, report finalising and export) or stamp
`actor = agent`.

## What changes

1. **MCP requires a token.** `/mcp` and `/api/v1/mcp` answer `401` with
   `WWW-Authenticate: Bearer resource_metadata="…/.well-known/oauth-protected-resource"`
   unless the request carries `Authorization: Bearer <token>` for a token
   that exists, is not revoked and has not expired.
2. **A development mode** keeps the old behaviour for local experiments:
   `PHANTOM_MCP_AUTH=dev`. It is refused at startup unless the API binds to
   loopback, logs a warning on every start, shows a banner in the
   interface, and still applies every hard user-only rule. The default is
   `token`.
3. **The agent flag becomes a principal.** The context variable holds a
   `Principal` (kind, agent id, token id, permitted vaults, grants,
   transport). `in_agent_call()` keeps its meaning for the existing call
   sites, so those hard rules stay exactly as they are; new checks read the
   grants (see `agent-permissions.md`).

## Personal access tokens

These are **local personal access tokens**, not OAuth. Phantom never calls
them OAuth.

- Format: `phm_pat_<lookup>_<secret>`. `lookup` is 12 base32 characters,
  unique and indexed; `secret` is 32 random bytes from `secrets`, base64url.
  The `phm_` prefix lets secret scanners recognise a leaked token.
- Storage: only `lookup` and `HMAC-SHA256(pepper, secret)`. The pepper is
  derived with HKDF from the existing configuration key
  (`~/.phantom/config.key`, 0600, or `PHANTOM_CONFIG_KEY`), so a copy of
  the database alone cannot test guesses.
- Verification: find the row by `lookup`, compare with
  `hmac.compare_digest`; when the lookup misses, a dummy digest is still
  computed so timing does not reveal which lookups exist.
- The full token is returned **once**, in the create and rotate responses.
  It never appears in logs (they show `phm_pat_<lookup>…`), localStorage,
  exports, list responses or audit rows.
- Fields: name, description, permitted vaults (or all vaults, off by
  default), grants, expiry, created, last used (time and address), revoked
  (time and reason), the token it was rotated from.
- **Rotate** issues a new secret with the same grants and revokes the old
  one at once. **Revoke** is immediate: MCP is stateless and authenticates
  every request, and open `subscriptions/listen` and Bridge event streams
  of that token are closed by the `agent.token.revoked` event. Tasks of the
  token's agents are cancelled with reason `authorization_changed`, pending
  approvals expire and queued messages to them fail.

Token management is a **user-only** REST surface
(`/api/v1/connections/tokens…`). Requests that carry `Authorization` or MCP
headers are refused there, and the service refuses inside any agent call,
so an agent can never mint, widen or extend a token. There are no MCP tools
for it (listed as exempt in the parity matrix with that reason).

## Agent identity

Every connection gets a stable identity assigned by the backend
(`agents` table): public id, display name, implementation, connection
type (`mcp`, `bridge`, `provider`, `remote`), protocol version, declared
capabilities, token reference, status, timestamps. An MCP agent is keyed
by its token and the client name from `initialize`; whatever the client
says about itself is stored as **declared**. What it may do always comes
from the token's grants. An `actor` or `agent` field inside a request body
is ignored: attribution is taken from the authenticated principal only.

Status: `disconnected`, `connecting`, `connected`, `degraded`, `expired`,
`revoked`. An agent is shown as connected only after it actually talked to
Phantom (MCP request or Bridge `hello`), never because a token exists.

## Protected resource metadata

`/.well-known/oauth-protected-resource` (RFC 9728) describes the MCP
resource and states that it accepts locally issued bearer tokens. Standard
OAuth authorization (authorization server metadata, audience-bound tokens,
dynamic client registration) is required for **remote** MCP deployments
and is planned with Remote Access (`agent-bridge.md`, connection mode C);
it is not part of the local token mechanism.

## Connecting a client

The token sheet in Settings → Connections → MCP shows copyable
configurations, for example:

```bash
claude mcp add --transport http phantom http://127.0.0.1:8000/mcp \
  --header "Authorization: Bearer phm_pat_…"
```

The stdio bridge (`backend/mcp_server.py`) reads `PHANTOM_MCP_TOKEN` and
sends it as a bearer token.

## Remaining trust boundary

The REST API used by Phantom's own interface stays unauthenticated on
loopback: a request without a token is the user. A local process running
as the same user can therefore still act as the user; this is documented
in `docs/roadmap/status.md`. Agent tokens presented on REST (the Bridge)
always produce an agent principal.
