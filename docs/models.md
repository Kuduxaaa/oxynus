# Phantom: data models

This document lists every SQLAlchemy model in `backend/app/models/`. Concrete
models inherit from `BaseModel`, which provides `id`, `created_at` and
`updated_at`. The schema is managed by Alembic (`backend/migrations/`), and
`migrations/env.py` imports `app.models` to collect the metadata.

Each model is marked with how it is exposed today:

- **API**: has REST endpoints under `/api/v1` (and the matching MCP tools)
  and is used by the UI.
- **Schema only, not exposed yet**: the table exists, but no router,
  service or UI reads or writes it.

| Model | Table | Exposure |
|---|---|---|
| [Vault](#vault) | `vaults` | API: `/vaults` |
| [Target](#target) | `targets` | API: `/vaults/{id}/targets` |
| [Scan](#scan) | `scans` | API: `/vaults/{id}/scans`, `/engines` |
| [Finding](#finding) | `findings` | API: `/findings` |
| [Signature](#signature) | `signatures` | API: `/signatures` |
| [ProxyFlow](#proxyflow) | `proxy_flows` | API: `/vaults/{id}/flows`, `/vaults/{id}/replay` |
| [WsSession, WsFrame](#wssession-wsframe) | `ws_sessions`, `ws_frames` | API: `/vaults/{id}/flows/{flow_id}/frames` ([websocket.md](websocket.md)) |
| [AppSetting](#appsetting) | `app_settings` | Indirect: through `/proxy/settings`, `/proxy/intercept` and `/proxy/intercept/rules` |
| [Asset](#asset) | `assets` | Schema only, not exposed yet |
| [Module](#module) | `modules` | Schema only, not exposed yet |
| [Workflow](#workflow) | `workflows` | Schema only, not exposed yet |
| [Note, NoteFolder, NoteRevision, NoteLink](#note-notefolder-noterevision-notelink) | `research_notes`, `note_folders`, `note_revisions`, `note_links`, `note_tags` | API: `/vaults/{id}/notes` ([notes.md](notes.md)) |
| Comparison | `comparisons` | API: `/vaults/{id}/comparisons` ([comparer.md](comparer.md)) |
| [AgentToken, Agent, AgentAudit](#agenttoken-agent-agentaudit) | `agent_tokens`, `agent_token_vaults`, `agents`, `agent_audit` | API: `/connections/...` (user only; [agent-authentication.md](agent-authentication.md)) |
| [Agent Bridge models](#agent-bridge-models) | `agent_conversations`, `agent_messages`, `agent_tasks`, `agent_approvals`, `agent_events`, `workspace_contexts` | API: `/bridge/...` (agents with `bridge` grants and the user; [agent-protocol.md](agent-protocol.md)) |
| [SystemConfig](#systemconfig) | `system_configs` | Not in the schema: no migration creates the table |

---

## BaseModel

**File:** `base.py` · **Abstract:** yes

| Field | Type | Notes |
|---|---|---|
| `id` | Integer | Primary key, indexed |
| `created_at` | DateTime (tz) | `server_default=now()` on insert |
| `updated_at` | DateTime (tz) | Set to `now()` on update; null until the first update |

---

## Vault

**File:** `vault.py` · **Table:** `vaults` · **Exposure:** API

A research program (bug bounty program or engagement). It is the context of
the workstation: targets, scans, findings, proxy traffic and notes belong to
one vault.

| Field | Type | Notes |
|---|---|---|
| `name` | String(255) | Not null, indexed |
| `platform` | Enum `PlatformType` | Not null, default `CUSTOM` |
| `target_domain` | String(255) | Not null |
| `program_url` | String(255) | Nullable |
| `scope_rules` | JSON | Not null, default `{"in": [], "out": []}`: lists of exact hosts, `*.` suffixes, IP literals or CIDR ranges, stored canonical |

**Relationships (backrefs defined on the child models):** `targets` (1→N,
`cascade='all, delete-orphan'`), `proxy_flows` (1→N, `cascade='all,
delete-orphan'`), `workflows` (1→N). Notes and note folders reference the
vault by foreign key only (no ORM relationship).

**Methods:** `scope` (property) builds an immutable `ScopePolicy`
(`app/core/scope.py`) from `scope_rules`. `is_in_scope(domain)` is
`scope.allows(domain)`, so it is true when an in-pattern matches and no
out-pattern does. `is_out_scope(domain)` is its negation.

Scope patterns (`app/core/scope_patterns.py`) are validated when a vault is
saved: `example.com` matches only that host, `*.example.com` every name
below it (not the apex), `10.0.0.0/24` every address in the range.
Anything wider, such as `*example.com` (which would also match
`evilexample.com`), is refused with 422 and the index of the pattern.
Patterns stored by older versions stay conservative: an invalid in-pattern
matches nothing, an invalid out-pattern keeps its old wildcard match.

### `PlatformType`
`HACKERONE`, `BUGCROWD`, `INTIGRITI`, `YESWEHACK`, `CUSTOM` (stored as
lowercase values, for example `hackerone`).

---

## Target

**File:** `target.py` · **Table:** `targets` · **Exposure:** API

A specific asset inside a Vault. It is self-referential, so it supports
hierarchies such as Domain → Subdomain → Endpoint.

| Field | Type | Notes |
|---|---|---|
| `identifier` | String(512) | Not null, indexed |
| `target_type` | Enum `TargetType` | Not null, default `WEB` |
| `vault_id` | FK → `vaults.id` | Nullable, indexed, `ON DELETE CASCADE` |
| `parent_id` | FK → `targets.id` | Nullable, `ON DELETE SET NULL` |
| `status` | Enum `TargetStatus` | Not null, default `ACTIVE` |
| `is_wildcard` | Boolean | Default `False` |
| `ip_address` | String(45) | Nullable, IPv4 or IPv6 |
| `tech_stack` | JSON | Nullable |
| `risk_score` | Integer | Default `0` |
| `description` | Text | Nullable |
| `last_scanned_at` | DateTime | Nullable, naive UTC |

**Relationships:** `vault` (backref `Vault.targets`), `children` / `parent`
(self, `children` has `cascade='all, delete-orphan'`), and the backrefs
`assets`, `scans`, `findings` (1→N, each `cascade='all, delete-orphan'`).

**Methods:** `mark_scanned()` sets `last_scanned_at` to `datetime.utcnow()`.

### `TargetType`
`WEB`, `API`, `MOBILE`, `NETWORK`, `CLOUD`, `OTHER`

### `TargetStatus`
`ACTIVE`, `ARCHIVED`, `BLACKLISTED`, `VULNERABLE`

---

## Scan

**File:** `scan.py` · **Table:** `scans` · **Exposure:** API

One execution of an engine pipeline against a target. The lifecycle is an
explicit state machine. A transition it does not allow raises
`InvalidStateError`.

| Field | Type | Notes |
|---|---|---|
| `target_id` | FK → `targets.id` | Not null, indexed, `ON DELETE CASCADE` |
| `module_id` | FK → `modules.id` | Nullable, `ON DELETE SET NULL` |
| `scan_type` | Enum `ScanType` | Not null |
| `status` | Enum `ScanStatus` | Not null, default `QUEUED` |
| `config` | JSON | Default `{}` |
| `result_summary` | JSON | Default `{}` |
| `error_message` | Text | Nullable |
| `assets_discovered` | Integer | Default `0` |
| `findings_count` | Integer | Default `0` |
| `started_at` | DateTime (tz) | Nullable; set by `start()` |
| `completed_at` | DateTime (tz) | Nullable |
| `duration_seconds` | Integer | Nullable |
| `triggered_by` | String(50) | Default `'manual'` |

**Indexes:** `ix_scan_target_status (target_id, status)`,
`ix_scan_module_type (module_id, scan_type)`.

**Relationships:** `target` (backref `Target.scans`), `module` (backref
`Module.scans`), `findings` (backref from `Finding.scan`,
`passive_deletes=True`).

**State machine (`TRANSITIONS`):**

| From | Allowed to |
|---|---|
| `QUEUED` | `RUNNING`, `CANCELLED`, `FAILED` |
| `RUNNING` | `COMPLETED`, `CANCELLED`, `FAILED` |
| `PAUSED` | `CANCELLED`, `FAILED` |

`PAUSED` is reserved and unreachable: the runner cannot pause a scan
(pausing needs checkpointing in the signature engine, see the roadmap), so
no transition leads into it and it cannot resume to `RUNNING`. It stays in
the enum for the stored column type and counts as active; a legacy row in
that state can only be failed or cancelled, which the runner's startup
recovery does. Terminal statuses have no outgoing transitions
(`tests/test_model_fixes.py`).

**Methods:** `is_active` (property: status in `ACTIVE_STATUSES`),
`start()` (to `RUNNING`, sets `started_at`), `complete()`, `cancel()`,
`fail(error)`. The last three set `completed_at` and `duration_seconds`, and
`fail` also records `error_message`.

**Module constants:** `ACTIVE_STATUSES = {QUEUED, RUNNING, PAUSED}`,
`TERMINAL_STATUSES = {COMPLETED, CANCELLED, FAILED}` (both exported from
`app.models`).

### `ScanType`
`SUBDOMAIN_ENUM` (`subdomain_enumeration`), `JAVASCRIPT_ANALYSIS`,
`SERVICE_DETECTION`, `DNS_RESOLUTION`, `PORT_SCAN`, `WEB_CRAWL`,
`TECHNOLOGY_DETECTION`, `SSL_ANALYSIS`, `VULNERABILITY_SCAN`,
`CUSTOM_SIGNATURE`, `FULL_RECON`

### `ScanStatus`
`QUEUED`, `RUNNING`, `PAUSED`, `COMPLETED`, `CANCELLED`, `FAILED`

---

## Finding

**File:** `finding.py` · **Table:** `findings` · **Exposure:** API

A discovered vulnerability or security issue, with triage status, evidence
and bounty information.

| Field | Type | Notes |
|---|---|---|
| `scan_id` | FK → `scans.id` | Nullable, indexed, `ON DELETE SET NULL` (findings survive scan deletion; manual findings have no scan) |
| `target_id` | FK → `targets.id` | Not null, indexed, `ON DELETE CASCADE` |
| `signature_id` | FK → `signatures.id` | Nullable, `ON DELETE SET NULL` |
| `title` | String(500) | Not null |
| `description` | Text | Nullable |
| `severity` | Enum `Severity` | Not null, indexed, default `INFO` |
| `status` | Enum `FindingStatus` | Not null, default `NEW` |
| `cvss_score` | String(10) | Nullable |
| `cve_id` | String(50) | Nullable |
| `cwe_id` | String(50) | Nullable |
| `evidence` | JSON | Default `{}` |
| `remediation` | Text | Nullable |
| `affected_url` | Text | Nullable |
| `affected_parameter` | String(255) | Nullable |
| `poc` | Text | Nullable, proof of concept |
| `is_duplicate` | Boolean | Default `False` |
| `duplicate_of_id` | FK → `findings.id` | Nullable, `ON DELETE SET NULL`; no ORM relationship is defined |
| `reported_at` | DateTime (tz) | Nullable; aware UTC (migration `b5c8e2f41d07`) |
| `bounty_amount` | Integer | Nullable |

**Relationships:** `scan` (backref `Scan.findings`), `target` (backref
`Target.findings`), `signature` (backref `Signature.findings`).

**Methods:** `mark_false_positive()`, `mark_reported()`. `mark_reported()`
sets `REPORTED` and records `reported_at` as an aware UTC time; the first
report time is kept if the finding is reported again, as in the API.

### `Severity`
`INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`

### `FindingStatus`
`NEW`, `TRIAGING`, `VALIDATED`, `REPORTED`, `ACCEPTED`, `RESOLVED`,
`DUPLICATE`, `FALSE_POSITIVE`, `WONT_FIX`

---

## Signature

**File:** `signature.py` · **Table:** `signatures` · **Exposure:** API

Detection signatures (templates): what to look for and how to detect it.
Built-in signatures are synced from the bundled template directory and are
read-only. User signatures are created and edited in the workstation.

| Field | Type | Notes |
|---|---|---|
| `name` | String(255) | Not null, indexed (not unique) |
| `signature_id` | String(100) | Not null, unique, indexed |
| `signature_type` | Enum `SignatureType` | Not null |
| `version` | String(50) | Not null, default `'1.0'` |
| `author` | String(100) | Nullable |
| `description` | Text | Nullable |
| `icon` | String(50) | Nullable |
| `severity` | String(20) | Default `'info'` (a plain string, not the `Severity` enum) |
| `language` | Enum `SignatureLanguage` | Not null, default `YAML` |
| `template` | Text | Not null, the signature body |
| `matchers` | JSON | Default `[]` |
| `extractors` | JSON | Default `[]` |
| `references` | JSON | Default `[]` |
| `tags` | JSON | Default `[]` |
| `cve_id` | String(50) | Nullable |
| `cwe_id` | String(50) | Nullable |
| `is_active` | Boolean | Indexed, default `True` |
| `is_verified` | Boolean | Default `False` |
| `false_positive_rate` | Integer | Default `0` |
| `execution_count` | Integer | Default `0` |
| `success_count` | Integer | Default `0` |
| `category` | String(100) | Nullable, indexed |
| `requires_auth` | Boolean | Default `False` |
| `source` | Enum `SignatureSource` | Not null, indexed, default `USER` |
| `source_path` | String(500) | Nullable, template file of a built-in signature |
| `signature_metadata` | JSON | Default `{}` |

**Indexes:** `ix_signature_type_active (signature_type, is_active)`.

**Relationships:** `findings` (backref from `Finding.signature`).

**Methods:** `increment_execution()`, `increment_success()`, `activate()`,
`deactivate()`, `success_rate` (property, integer percentage, `0` when never
executed).

### `SignatureType`
`VULNERABILITY`, `CONFIGURATION`, `INFORMATION_DISCLOSURE`,
`TECHNOLOGY_DETECTION`, `CUSTOM`

### `SignatureSource`
`BUILTIN` (synced from templates, read-only), `USER`

### `SignatureLanguage`
`YAML`, `JSON`

---

## ProxyFlow

**File:** `proxy_flow.py` · **Table:** `proxy_flows` · **Exposure:** API

One HTTP request/response exchange in a vault's history, captured by the
proxy or sent from the replay tool. See
[PhProxy_Guide.md](PhProxy_Guide.md#what-is-captured) for how flows are
captured and displayed.

| Field | Type | Notes |
|---|---|---|
| `vault_id` | FK → `vaults.id` | Not null, indexed, `ON DELETE CASCADE` |
| `source` | Enum `FlowSource` | Not null, default `PROXY` |
| `method` | String(16) | Not null |
| `scheme` | String(8) | Not null, `http` or `https` |
| `host` | String(255) | Not null, indexed |
| `port` | Integer | Not null |
| `path` | Text | Not null |
| `query` | Text | Nullable, raw query without `?` |
| `http_version` | String(16) | Nullable |
| `request_headers` | JSON | Default `[]`, ordered `[name, value]` pairs |
| `request_body` | LargeBinary | Nullable, raw bytes up to `PROXY_BODY_LIMIT`, content codings kept |
| `request_size` | Integer | Default `0`, full size seen on the wire |
| `request_truncated` | Boolean | Default `False` |
| `status_code` | Integer | Nullable, indexed; null when no response arrived |
| `response_headers` | JSON | Default `[]`, ordered `[name, value]` pairs |
| `response_body` | LargeBinary | Nullable, as for the request |
| `response_size` | Integer | Default `0` |
| `response_truncated` | Boolean | Default `False` |
| `mime_type` | String(255) | Nullable, response `Content-Type` without parameters |
| `duration_ms` | Integer | Nullable |
| `in_scope` | Boolean | Not null, indexed, default `False`; set from the vault scope at capture time |
| `error` | Text | Nullable, for example `Dropped in intercept` |
| `intercepted` | Boolean | Not null, default `False` (server default `false`): a side was held in intercept |
| `edited` | Boolean | Not null, default `False` (server default `false`): a held side was edited before sending |
| `kind` | String(16) | Not null, default `http` (server default): `websocket` for the handshake of a WebSocket session ([websocket.md](websocket.md)) |

The stored messages are always the ones that were actually sent.

**Indexes:** `ix_flow_vault_id_desc (vault_id, id)` for newest-first paging; `ix_flow_vault_created (vault_id, created_at)` for retention by age ([capture.md](capture.md)).

**Relationships:** `vault` (backref `Vault.proxy_flows`, `cascade='all,
delete-orphan'`, `passive_deletes=True`).

**Properties:** `url`, the absolute URL with a non-default port and the
query string.

### `FlowSource`
`PROXY` (`proxy`, captured by the intercepting proxy), `REPLAY` (`replay`,
sent from the replay tool)

### `FlowKind`
`HTTP` (`http`), `WEBSOCKET` (`websocket`); stored as the value.

---

## WsSession, WsFrame

**File:** `websocket.py` · **Tables:** `ws_sessions`, `ws_frames` · **Exposure:** API ([websocket.md](websocket.md))

`WsSession` (BaseModel) is the summary of one WebSocket session: `flow_id`
(FK → `proxy_flows.id`, unique, `ON DELETE CASCADE`), `client_frames`,
`server_frames`, `client_bytes`, `server_bytes`, `stored_bytes`,
`dropped_frames` (integers, server default `0`), `extensions`,
`protocol` (String(255)), `opened_at`, `closed_at` (DateTime tz),
`close_code`, `close_reason`, `closed_by` (`client`/`server`), `error`.

`WsFrame` (plain `Base`, no created/updated stamps) is one message:
`flow_id` (FK → `proxy_flows.id`, `ON DELETE CASCADE`), `seq`, `direction`
(String(8)), `opcode` (SmallInteger, RFC 6455 number), `payload`
(LargeBinary, nullable), `size`, `wire_size`, `truncated`, `masked`,
`compressed`, `inflated`, `fragments`, `close_code`, `close_reason`,
`observed_at` (DateTime tz, not null).

**Constraints and indexes:** `uq_ws_frame_flow_seq (flow_id, seq)` for
keyset paging; `ix_ws_frame_flow_direction (flow_id, direction, seq)`.

---

## AppSetting

**File:** `app_setting.py` · **Table:** `app_settings` · **Exposure:**
indirect

A persisted workstation setting, stored as a JSON value under a dotted key.
Saved values take precedence over environment defaults. It is read and
written through `SettingService` (`app/services/setting_service.py`) and
`AppSettingRepository`. There is no generic settings endpoint.

| Field | Type | Notes |
|---|---|---|
| `key` | String(128) | Not null, unique, indexed |
| `value` | JSON | Not null |

Keys in use:

| Key | Written by | Value |
|---|---|---|
| `proxy.listen` | `PUT /api/v1/proxy/settings` | `{"host": str, "port": int}` |
| `proxy.intercept` | `PUT /api/v1/proxy/intercept` | `{"requests", "responses", "in_scope_only"}` booleans (the switch itself is not persisted) |
| `proxy.intercept.rules` | `PUT /api/v1/proxy/intercept/rules` | Ordered list of intercept filter rules |
| `proxy.capture` | `PUT /api/v1/proxy/capture` | Capture filter, rules and body limits ([capture.md](capture.md)) |
| `proxy.retention` | `PUT /api/v1/proxy/retention` | History retention policy ([capture.md](capture.md#retention-proxyretention)) |

---

## ResearchAsset, AssetObservation, AssetRelation, AssetEvent, AssetSyncState

**Files:** `research_asset.py`, `asset_graph.py` · **Tables:**
`research_assets`, `asset_observations`, `asset_relations`,
`asset_events`, `asset_sync_states` · **Exposure:** REST
`/vaults/{id}/assets` and MCP `asset_*` (interface in progress) ·
**Migration:** `b7e5c3a9d2f8` (additive). Full contract in
[assets.md](assets.md).

| Model | Key fields |
|---|---|
| `ResearchAsset` | `vault_id` (FK, cascade), `asset_type`, `key` (unique per vault and type), `value`, `host`, `review` (`discovered` / `accepted` / `ignored`), `scope` (`in` / `out` / `unknown`, computed), `active`, `first_seen_at`, `last_seen_at`, `reviewed_at`, `observation_count`, `confidence`, `sources` JSON, `attributes` JSON, `custom_fields` JSON, `origin`, `actor` |
| `AssetObservation` | `asset_id` (cascade), `vault_id`, `source_kind`, `source_ref` (unique per asset and kind), `source_id`, `observed_at`, `confidence`, `details` |
| `AssetRelation` | `source_asset_id` / `target_asset_id` (cascade), `relation`, `peer_kind` (`asset` / `finding` / `target`), `peer_id` (unique per source, relation, peer), `origin`, `sources`, `confidence`, `observation_count`, first / last seen, `details` |
| `AssetEvent` | `asset_id` (cascade), `kind`, `actor`, `details`; newest 100 per asset kept |
| `AssetSyncState` | `vault_id` (unique), `flow_watermark`, `synced_at`, `rebuilt_at`, `stats` |

Types, states, sources and relations are plain strings (enums in
`app/core/assets/types.py`), so no database enum type exists.

**Retired `assets` table.** The earlier target-scoped `Asset` model
(`AssetType`, `AssetStatus`, global SHA-256 `asset_hash`) was schema
only and never written. Its table stays in existing databases, unmapped
and ignored by `alembic check` (`RETIRED_TABLES`); the migration copied
its rows of known types into `research_assets`.

---

## Module

**File:** `module.py` · **Table:** `modules` · **Exposure:** schema only, not
exposed yet

A reusable scanner module, meant to be loaded dynamically by `python_class`.
Scans run through the engine registry (`GET /api/v1/engines`) and do not
create Module rows today, so `Scan.module_id` stays null.

| Field | Type | Notes |
|---|---|---|
| `name` | String(255) | Not null, unique, indexed |
| `display_name` | String(255) | Not null |
| `module_type` | Enum `ModuleType` | Not null |
| `version` | String(50) | Not null |
| `description` | Text | Nullable |
| `author` | String(100) | Nullable |
| `icon` | String(50) | Nullable |
| `python_class` | String(255) | Not null, dotted path to the implementation |
| `default_config` | JSON | Default `{}` |
| `required_config` | JSON | Default `[]` |
| `outputs` | JSON | Default `[]` |
| `dependencies` | JSON | Default `[]` |
| `tags` | JSON | Default `[]` |
| `is_active` | Boolean | Default `True` |
| `status` | Enum `ModuleStatus` | Nullable, default `ACTIVE` |
| `execution_count` | Integer | Default `0` |
| `average_duration` | Integer | Default `0` |
| `success_rate` | Integer | Not null, default `100`, range 0 to 100 |
| `documentation_url` | String(500) | Nullable |

**Relationships:** `scans` (backref from `Scan.module`).

**Methods:** `increment_execution()`, `activate()`, `deactivate()`,
`record_execution(duration, success)`, which updates the running average
duration and moves `success_rate` up or down by 1 (clamped to 0 to 100).

### `ModuleType`
`RECONNAISSANCE`, `VULNERABILITY`, `EXPLOITATION`, `INTELLIGENCE`, `NETWORK`,
`UTILITY`, `CUSTOM`, `WEB`

### `ModuleStatus`
`ACTIVE`, `INACTIVE`, `DEPRECATED`, `TESTING`

---

## Workflow

**File:** `workflow.py` · **Table:** `workflows` · **Exposure:** schema only,
not exposed yet

Automated scan chains, for example Subdomain Enum → DNS Resolution → Port
Scan → Vuln Scan.

| Field | Type | Notes |
|---|---|---|
| `name` | String(255) | Not null, unique |
| `description` | Text | Nullable |
| `vault_id` | FK → `vaults.id` | Nullable, `ON DELETE CASCADE` |
| `steps` | JSON | Not null, step definitions |
| `triggers` | JSON | Default `[]` |
| `schedule` | String(100) | Nullable |
| `is_active` | Boolean | Default `True` |
| `status` | Enum `WorkflowStatus` | Nullable, default `DRAFT` |
| `execution_count` | Integer | Default `0` |
| `last_executed_at` | DateTime | Nullable |

**Relationships:** `vault` (backref `Vault.workflows`).

### `WorkflowStatus`
`DRAFT`, `ACTIVE`, `PAUSED`, `ARCHIVED`

---

## Note, NoteFolder, NoteRevision, NoteLink

**File:** `notes.py` · **Tables:** `research_notes`, `note_folders`,
`note_revisions`, `note_links`, `note_tags` · **Exposure:** API
([notes.md](notes.md))

The research notebook. A Note (`research_notes`) belongs to a vault
(`ON DELETE CASCADE`) and optionally a NoteFolder (`ON DELETE SET NULL`).

| Field | Type | Notes |
|---|---|---|
| `vault_id` | FK → `vaults.id` | Not null, `ON DELETE CASCADE` |
| `folder_id` | FK → `note_folders.id` | Nullable, `ON DELETE SET NULL` |
| `title` | String(200) | Not null |
| `body` | Text | Not null, Markdown up to 1 MiB |
| `size`, `tasks_total`, `tasks_done` | Integer | Read from the body on save |
| `pinned` | Boolean | Default `False` |
| `template` | String(16) | Nullable: `journal`, `hypothesis`, `checklist`, `timeline`, `finding` |
| `actor` | String(8) | `user` or `agent` (last writer) |
| `archived_at` | DateTime (tz) | Nullable |

**Relationships:** `tags` (many-to-many with `Tag` through `note_tags`,
both sides `ON DELETE CASCADE`).

NoteFolder (`note_folders`): `vault_id` (CASCADE), `parent_id` (self,
SET NULL), `name` String(100). NoteRevision (`note_revisions`): `note_id`
(CASCADE), `title`, `body`, `size`, `actor`, `created_at`, `updated_at`.
NoteLink (`note_links`): primary key (`note_id`, `kind`, `object_id`),
`vault_id`; no foreign key to the referenced object, so deleting an object
never touches a note.

The initial schema's `notes` table (fields `title`, `content`,
`note_type`, `note_tags`, `is_pinned`, `vault_id`, `target_id`) was an
early draft that nothing used. It stays in existing databases, is no
longer mapped, and is ignored by `alembic check` (`RETIRED_TABLES` in
`migrations/env.py`).

---

## AgentToken, Agent, AgentAudit

**File:** `agent.py` · **Tables:** `agent_tokens`, `agent_token_vaults`,
`agents`, `agent_audit` · **Migration:** `c4e9a7f2b1d3` · **Exposure:**
REST `/api/v1/connections/...`, user only; never through MCP

Agent identity of Phase A ([agent-authentication.md](agent-authentication.md),
[agent-permissions.md](agent-permissions.md)).

`AgentToken`: a local personal access token. Tokens are revoked, never
deleted.

| Field | Type | Notes |
|---|---|---|
| `name`, `description` | String(120), Text | User's labels |
| `lookup` | String(12) | Unique, indexed; the `phm_pat_<lookup>` part |
| `digest` | String(64) | `HMAC-SHA256(pepper, secret)` hex; the secret is never stored |
| `grants` | JSON | `{resource: [action, ...]}`, validated by `GrantSet.parse` |
| `all_vaults` | Boolean | Default false; otherwise `agent_token_vaults` lists the vaults |
| `expires_at` | DateTime (tz) | Null: never expires |
| `last_used_at`, `last_used_ip` | DateTime (tz), String(64) | Recorded at most every 15 s per address |
| `revoked_at`, `revoked_reason` | DateTime (tz), String(32) | `user` or `rotated` |
| `rotated_from_id` | FK `agent_tokens.id` | `SET NULL` |

`agent_token_vaults`: (`token_id`, `vault_id`) primary key, both `CASCADE`
(deleting a vault removes it from every token).

`Agent`: one client using one token, unique per (`token_id`,
`client_key`); `client_key` is the `clientInfo.name` of `initialize`, empty
when the client sent none.

| Field | Type | Notes |
|---|---|---|
| `public_id` | String(24) | Unique, `agt_<16 base32>`; the id the API uses |
| `token_id` | FK `agent_tokens.id` | `CASCADE`; moves to the new token on rotation |
| `display_name` | String(120) | From `clientInfo.title` / name at first sight; user may rename |
| `implementation`, `implementation_version` | String(160), String(64) | Declared by the client |
| `connection_type` | String(16) | `mcp` (Bridge, provider, remote later) |
| `protocol_version` | String(32) | Declared in `initialize` |
| `declared_capabilities` | JSON | Client capabilities as declared (bounded to 4 KB) |
| `status` | String(16) | Last recorded state (`connecting`, `connected`, `disconnected`); the shown status is computed (`services/agents/status.py`) |
| `first_seen_at`, `last_seen_at`, `last_ip`, `disconnected_at` | DateTime (tz), String(64) | Activity |
| `consecutive_failures` | Integer | Failed or refused operations in a row; 3+ shows `degraded` |

`AgentAudit`: one audited operation. `vault_id` is a plain integer (no
foreign key) so the trail survives a deleted vault; `agent_id` and
`token_id` are `SET NULL`.

| Field | Type | Notes |
|---|---|---|
| `actor` | String(8) | `agent`, `dev` or `user` |
| `transport` | String(16) | `mcp`, `rest`, `in-process` |
| `operation` | String(64) | Tool name, resource URI template, `initialize`, `authenticate`, `token.create`… |
| `resource`, `action` | String(24), String(16) | The grant checked |
| `outcome`, `error_code` | String(8), String(48) | `ok`, `denied`, `error` and the error code |
| `object_refs` | JSON | `*_id` / `*_ids` arguments only; never other arguments or content |

Indexes: `(created_at, id)`, `(agent_id, id)`, `(vault_id, id)`. Bounded to
the newest 20 000 rows and 90 days.

---

## Agent Bridge models

**Files:** `bridge.py`, `bridge_work.py`, `bridge_events.py` · **Migration:**
`d8f2a6c4e1b9` (additive) · **Exposure:** REST `/api/v1/bridge/...`, MCP
inbox tools ([agent-protocol.md](agent-protocol.md))

`AgentConversation` (`agent_conversations`): `vault_id` (`CASCADE`),
`title` (200), `agent_id` (FK `agents`, `SET NULL`) or `provider_id`
(String 64, Phase D), `pinned`, `archived_at`, `share_context` (default
true; false for agent-opened), `created_by_kind` / `created_by_agent_id`,
`last_seq` (incremented with each message), `last_event_id`,
`last_message_at`. Indexes `(vault_id, archived_at, last_message_at)`,
`(agent_id, vault_id)`.

`AgentMessage` (`agent_messages`): `conversation_id` (`CASCADE`),
`vault_id`, `seq`, `sender_kind` (`user`, `agent`, `provider`,
`system`), `sender_agent_id`, `sender_key` (`user`, `agent:<id>`,
`provider:<id>`), `type`, `content` (Text, 64 000 characters), `refs`
(JSON references), `task_id` (`SET NULL`), `delivery` (`queued`,
`delivered`, `failed`), `failed_reason`, `delivered_at`, `failed_at`,
`attempts`, `streaming`, `completed_at`, `idempotency_key` (128).
Unique `(conversation_id, seq)` and `(conversation_id, sender_key,
idempotency_key)`; index `(delivery, conversation_id)`.

`AgentTask` (`agent_tasks`): `vault_id`, `conversation_id` (`SET NULL`),
`requested_by_kind` / `requested_by_agent_id`, `assigned_agent_id`,
`action` (200), `instructions` (20 000), `context_refs`, `state`
(`app/core/bridge/tasks.py`), `state_reason`, `progress` (`{percent,
text}`), `result_text`, `result_refs`, `error` (`{code, message}`),
`attempts`, `max_attempts`, `lease_id` (32 hex), `lease_expires_at`,
`deadline_at`, `sensitive`, `started_at`, `completed_at`,
`cancel_requested_at`. Indexes `(vault_id, state)`, `(assigned_agent_id,
state)`, `(state, lease_expires_at)`.

`AgentApproval` (`agent_approvals`): `vault_id`, `conversation_id` and
`task_id` (`CASCADE`), `message_id` (the request message, `SET NULL`),
`requested_by_agent_id`, `operation`, `resources`, `grant`, `reason`,
`state` (`pending`, `approved`, `denied`, `expired`), `expires_at`,
`decided_at`, `decided_by` (`user`), `note`.

`AgentEvent` (`agent_events`): `id` (AUTOINCREMENT: the resume cursor,
never reused), `vault_id`, `conversation_id`, `agent_id` (plain ids, no
foreign keys), `type`, `payload` (ids and small fields), `created_at`.
Written in the transaction of each change; the newest 50 000 rows and 30
days are kept. Indexes `(agent_id, id)`, `(created_at)`.

`WorkspaceContextRecord` (`workspace_contexts`): the last workspace context
of a vault (`vault_id` unique, `CASCADE`), `window`, `version`,
`context` (references and light summaries), `published_at`.

---

## SystemConfig

**File:** `system_config.py` · **Table:** `system_configs` · **Exposure:**
not in the schema

A key/value configuration store with optional Fernet encryption. It is not
exported from `app/models/__init__.py` and nothing imports it, so Alembic
does not see it and no migration creates `system_configs`. Settings the
workstation actually persists use [AppSetting](#appsetting).

| Field | Type | Notes |
|---|---|---|
| `key` | String(255) | Not null, unique, indexed |
| `value` | Text | Not null, encrypted when `is_encrypted` |
| `description` | String(500) | Nullable |
| `is_encrypted` | Boolean | Default `False` |
| `group` | String(100) | Default `'general'` |
| `created_at` | DateTime (tz) | Overrides the base column: not null, `server_default=now()` |
| `updated_at` | DateTime (tz) | Overrides the base column: not null, `server_default=now()`, `onupdate=now()` |

**Methods:** `set_value(raw_value, encrypt=False)`, `get_value()`.

The Fernet key comes from `PHANTOM_CONFIG_KEY` (a Fernet key in the
environment) or, without it, from the key file `CONFIG_KEY_FILE`
(`~/.phantom/config.key` by default), created once with mode 0600 on first
use (`app/core/config_key.py`). It is resolved lazily, never at import. A
key that is present but invalid raises `ConfigKeyError` instead of being
replaced, so values encrypted in one process still decrypt after a restart.
Back up the key file (or keep the variable) together with the database.

---

## Relationship map

```
Vault ──┬── Target ──┬── Scan ──── Finding
        │            ├── Finding
        │            └── (self: parent / children)
        ├── ProxyFlow
        ├── ResearchAsset ──┬── AssetObservation (source by id, no FK)
        │                   ├── AssetRelation (to asset FK; finding / target by id)
        │                   └── AssetEvent
        ├── AssetSyncState
        ├── Workflow
        ├── NoteFolder ── (self: parent)
        └── Note ──┬── NoteRevision
                   ├── NoteLink (kind + object id, no FK)
                   └── Tag (note_tags)

Module ──── Scan
Signature ── Finding
Finding ──── (self: duplicate_of_id, FK only)
AppSetting   (standalone key/value)
AgentToken ──┬── agent_token_vaults ── Vault
             ├── Agent
             └── AgentAudit (agent, token SET NULL; vault by id)
Vault ──┬── AgentConversation ──┬── AgentMessage (seq per conversation)
        │                       └── (agent SET NULL)
        ├── AgentTask ── (conversation, agents SET NULL)
        ├── AgentApproval ── (task, conversation CASCADE)
        └── WorkspaceContextRecord (one per vault)
AgentEvent   (vault, conversation, agent by id; ordered log)
SystemConfig (standalone, not migrated)
```

Delete behaviour: deleting a Vault removes its Targets, ProxyFlows,
Workflows, Notes and note folders (database `CASCADE`). Deleting a Vault also removes its
assets with their observations, relations, history and sync state, and its
Bridge conversations, messages, tasks, approvals and saved context (Bridge
events keep plain ids and age out with retention).
Deleting a Target removes its Scans and Findings (asset edges to them are
dropped at the next sync); notes that reference them keep the
reference, which reads as missing. Deleting a Scan keeps its Findings and
sets their `scan_id` to null.
