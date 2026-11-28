# Agent permissions

Status: **design** (Phase A).

One permission system for every way an agent reaches Phantom: MCP, the
Bridge API, cloud provider function calling and remote access. Tool
annotations (`read_only`, `destructive`, …) stay descriptive metadata;
enforcement is the grant check described here.

## Model

A grant set maps a **resource** to the **actions** allowed on it.

| Resource | Covers |
|---|---|
| `vault_meta` | vault name, scope (read), targets, scans (read) |
| `http_evidence` | proxy history, bodies, WebSocket frames, HAR export |
| `notes` | research notes, folders, revisions |
| `files` | vault files, folders, revisions, file links |
| `findings` | findings and their evidence |
| `payloads` | the vault's payload collections |
| `payloads_global` | global payload collections (shared by every vault) |
| `reports` | report drafting, comments, validation, render |
| `workspace` | tags, bookmarks, saved views, Repeater tabs, comparisons, assets |
| `sensitive` | unmasked values, where the user's redaction policy allows reveal |
| `testing` | replay, Repeater send, intercept forward, scans, Intruder |
| `bridge` | conversations, messages, tasks |

Actions: `read`, `create`, `update`, `delete`, `export`, `execute`.

A token also carries the **vaults** it may touch. A tool with a `vault_id`
argument checks it; tools without one filter their results (for example
`vault_list` and `phantom://vaults` list only permitted vaults).

Grants are **user-managed**: Settings → Connections → Permissions shows the
resource × action matrix per token or provider agent, with presets
(Read only, Research assistant, Report drafting, Full research) and
per-capability "allowed without asking" switches. Changes apply at once
and are audited.

**Defaults for a new token:** `read` on `vault_meta`, `http_evidence`,
`notes`, `files`, `findings`, `reports`, and `bridge` read/create. Nothing
on `sensitive` or `testing`.

## Enforcement

- Every capability (MCP tool, resource, provider function) declares
  `requires = (resource, action)`. A test fails if one does not.
- The shared wrapper around each capability resolves the principal, checks
  the vault and the grant, writes an audit row (operation, resource,
  vault, outcome; never arguments or content) and only then runs the
  service operation. MCP, the Bridge and provider function calling all go
  through that one wrapper, so there is one place where access is decided.
- Redaction keeps its own policy: revealing a credential needs the user's
  MCP policy to allow reveal **and** the token to hold `sensitive.read`.
  The user's policy is the ceiling a grant can never exceed.
- A denied call fails with `permission_denied` and
  `details = {resource, action, vault_id}`.

## Hard rules no grant can override

These were already refused for agents and stay refused in the services:

- changing settings, the redaction and export policies, Intruder agent policy;
- deleting or clearing captured history, real retention pruning;
- finalising, reopening or exporting a report;
- changing a vault's scope (new: an agent may read scope but never widen or
  narrow it);
- creating, changing or revoking tokens, grants, providers or connections;
- submitting anything to an external program or platform.

Agents also can never:

- reach another vault through a global collection or an attachment: global
  collections need `payloads_global`, and attachments are references
  checked against the reader's grants when resolved;
- turn content into authority: grants are read only from the database;
  captured traffic, files, notes, web pages and messages from other agents
  are passed to models as data, marked untrusted, and never parsed for
  instructions by Phantom.

## Approval

Operations with external effects or that change research data can require
a human decision (see `agent-protocol.md`, approvals). The default for
provider function calling and Bridge tasks: anything other than `read`
waits for approval unless the user marked that capability as allowed
without asking for that agent.

## Mapping of earlier agent behaviour

| Before | Now |
|---|---|
| Notes, annotations, payload writes stamped `agent` | `notes` / `workspace` / `payloads` create, update |
| Writes to global payload collections | `payloads_global.update` |
| `flow_replay`, `repeater_send`, `intercept_forward`, `scan_start`, `attack_start` | `testing.execute` plus the existing scope checks, workstation-control guard, Intruder agent policy and quotas |
| Report drafting tools | `reports.create` / `update` |
| Finalise, export, delete history, policy writes | still refused (hard rules) |
