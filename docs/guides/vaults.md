# Vaults and scope

A vault is the research context everything else in Phantom belongs to:
one bug bounty program, one client engagement or one lab. This guide
explains how to create a vault, write scope rules that the backend can
enforce, and manage the targets you test inside it.

## Vaults

Create a vault on the **Vaults** page, or with `POST /api/v1/vaults`.

| Field | Notes |
|---|---|
| `name` | Required |
| `platform` | `hackerone`, `bugcrowd`, `intigriti`, `yeswehack` or `custom` (default). A label for your own organisation; Phantom never contacts the platform. |
| `target_domain` | The program's main domain |
| `program_url` | Optional link to the program or engagement brief |
| `scope_rules` | `{"in": [...], "out": [...]}`, up to 500 patterns each |

The active vault is the context of the whole interface. The proxy
captures into it, and History, Repeater, Intruder, notes, findings and
reports all show that vault's objects. Each vault reports its number of
targets, findings by severity, active scans and last activity.

Right-click a vault in the list (or Shift+F10) to switch to it, rename it
in place (F2), copy its domain, open its program page, attach it to the
agent conversation, or delete it after a confirmation in the row.

Deleting a vault deletes everything it owns: targets, scans, findings,
captured traffic, notes, annotations, payload collections of the vault,
Repeater tabs, comparisons, assets and reports. Global payload
collections are shared by every vault and are not affected.

Vaults are isolated from each other. An id of another vault answers
exactly like an id that does not exist, in REST, in MCP and in note or
report references.

## Scope rules

Scope decides what Phantom will send traffic to. Each rule is one of:

| Pattern | Matches |
|---|---|
| `api.example.com` | That host only |
| `*.example.com` | Every name below `example.com`, not `example.com` itself (list the apex separately) |
| `10.0.0.5`, `::1` | That IP address |
| `10.0.0.0/24`, `2001:db8::/32` | Every address in the range |

A host is in scope when an in-rule matches and no out-rule does:
exclusions always win. Matching ignores case, a trailing dot and IPv6
brackets, and compares internationalised names in their punycode form, so
an exclusion cannot be bypassed by spelling a host differently.

Patterns that would match more than you wrote are refused when the vault
is saved, with a 422 that names the index of the pattern. For example
`*example.com` is refused because it would also match `evilexample.com`.
Patterns are stored in canonical form.

### Where scope is enforced

Scope is checked by the backend, for every client:

- when a target is created,
- when a scan starts (the start URL must be in scope),
- on every request a scan engine sends,
- on replay and Repeater sends, and on Intruder attacks,
- on every agent call that sends traffic.

Captured traffic is not blocked by scope, because you browse the
application yourself. Instead every flow is flagged `in_scope`, History
can highlight or filter on it, Intercept can be limited to in-scope hosts,
and capture filters can skip out-of-scope traffic entirely
([Capture and retention](./proxy/capture.md)).

### Editing scope from traffic

Every message view has a selection menu. Select a URL or host in a
request or response, and the menu offers to add that host to the active
vault's scope, remove it when it is already listed, or exclude it.

Vaults saved by older versions may hold patterns that are no longer
accepted. They stay conservative: an invalid in-rule matches nothing, so
scope can only shrink, and an invalid out-rule keeps its old wildcard
match, so exclusions are never dropped.

## Targets

A target is something inside the vault you intend to test: a web
application, an API, a mobile backend, a network range. Targets are
created on the **Targets** page or with
`POST /api/v1/vaults/{vault_id}/targets`, and the identifier must be in
scope. The same host cannot be added twice to one vault.

| Field | Notes |
|---|---|
| `identifier` | URL, host or address, normalised to its host for the scope check |
| `target_type` | `web` (default), `api`, `mobile`, `network`, `cloud` or `other` |
| `status` | `active` (default), `archived`, `blacklisted` or `vulnerable` |
| `description` | Free text |

Targets are what [scans](./scans.md) run against and what
[findings](./findings.md) are recorded on. They can carry tags, a
bookmark and a note like any other research object
([Annotations](./annotations.md)), and they feed the vault's
[assets](./assets.md).

## Emergency stop

**Stop all active work** in the command palette stops everything Phantom
sends to targets at once: queued and running scans are cancelled,
running Intruder attacks pause at their place, and Repeater sends in
flight are cancelled. Until you choose **Resume active work** on the
banner that appears on every page, any new scan, attack, Repeater send
or replay is refused with `409 engagement_halted`, whether you or an
agent asks for it. Proxy capture and Intercept go on, since they carry
your own browser's traffic. The stop survives a restart. Paused attacks
stay paused after Resume until you resume them.

`GET /api/v1/system/halt` returns the state; `POST /api/v1/system/halt
{reason}` and `POST /api/v1/system/resume` are for the user only, and
agents cannot call them. See `docs/design/engagement-safety.md`.

## REST and MCP

| Operation | REST | MCP tool |
|---|---|---|
| List, create | `GET`, `POST /api/v1/vaults` | `vault_list`, `vault_create` |
| Read, update, delete | `GET`, `PATCH`, `DELETE /api/v1/vaults/{vault_id}` | `vault_get`, `vault_update`, `vault_delete` |
| Scope review | `GET /api/v1/vaults/{vault_id}` (`scope_rules`) | `scope_rules` |
| Targets | `GET`, `POST /api/v1/vaults/{vault_id}/targets`, `PATCH`, `DELETE .../targets/{target_id}` | `target_list`, `target_create`, `target_get`, `target_update`, `target_delete` |

Agents need the `vault_meta` grant for these tools, and only see the
vaults their token names ([Agent permissions](../agents/permissions.md)).
`vault_delete` is marked destructive.

See [Data models](../reference/models/workspace.md#vault) for every stored field.
