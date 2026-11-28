# Agent Bridge protocol

Status: **design** (Phase B). Version `1`.

All routes live under `/api/v1/bridge`. Agents authenticate with a bearer
token holding `bridge` grants; Phantom's own interface calls the same
routes as the user. JSON everywhere; times are ISO 8601 UTC.

## Handshake

`POST /bridge/hello`

```json
{ "protocol": "1", "client": { "name": "my-agent", "version": "0.3.0" },
  "capabilities": ["messages", "tasks", "streaming", "approvals"] }
```

Answer:

```json
{ "agent_id": "ag_7f3c…", "protocol": "1",
  "granted": { "notes": ["read"], "bridge": ["read", "create"] },
  "vaults": [1], "server_capabilities": ["messages", "tasks", "streaming", "approvals", "polling"],
  "resume_after": 4812 }
```

The backend upserts the agent, records declared capabilities and marks it
`connected`. An unknown protocol version answers `426` with the supported
list.

## Objects

**Conversation**: `id`, `vault_id`, `title`, `agent_id` or `provider_id`,
`pinned`, `archived_at`, `created_by`, `created_at`, `last_event_id`.

**Message**

| Field | Notes |
|---|---|
| `id` | stable |
| `conversation_id` | |
| `seq` | order inside the conversation, gapless |
| `sender` | `{kind: user\|agent\|provider\|system, agent_id}` set by the server from the principal |
| `type` | `text`, `tool_call`, `tool_result`, `progress`, `error`, `approval_request`, `approval_response`, `attachment` |
| `content` | Markdown text, bounded |
| `refs` | `[{kind, id, revision_id?}]` research references, never copies |
| `task_id` | optional |
| `delivery` | `queued`, `delivered`, `failed` (+ `failed_reason`) |
| `created_at`, `delivered_at` | |

Sending requires an `Idempotency-Key` header. Repeating a send with the
same key returns the original message instead of creating a second one.

**Task**: `id`, `vault_id`, `conversation_id`, `requested_by`,
`assigned_agent_id`, `action`, `context_refs` (approved context only),
`state`, `progress {percent, text}`, `result_refs`, `error`, `attempts`,
`max_attempts`, `lease_id`, `lease_expires_at`, `deadline_at`,
`sensitive`, `created_at`, `completed_at`, `cancel_requested_at`.

## Task states

```
queued → delivered → running → completed
   │         │          ├→ awaiting_approval → running
   │         │          ├→ paused → queued
   │         │          ├→ failed
   ├→ expired │          └→ cancelled
   └→ cancelled ← (any non-final state)
```

- `POST /bridge/tasks/{id}/claim` moves `queued → delivered` and returns a
  `lease_id` (conditional update, so a second claim gets `409 conflict`).
- `progress`, `complete` and `fail` must present the current `lease_id`;
  a stale lease gets `409`, which protects against duplicate delivery.
- Leases expire; an expired lease returns the task to `queued` until
  `max_attempts` (default 3), then `failed`.
- **Restart recovery**: non-sensitive `delivered` and `running` tasks
  return to `queued`; **sensitive tasks become `paused` and wait for a
  person**; tasks past `deadline_at` expire; pending approvals past their
  expiry expire.
- **Authorization change** (revoke, rotate, grant change): the agent's
  open tasks are cancelled with `authorization_changed`.

## Approvals

When an operation needs a human decision the task moves to
`awaiting_approval` and the conversation gets an `approval_request` message
naming the operation, the resources involved and the grant it relies on.
`POST /bridge/approvals/{id}` with `{"decision": "approve" | "deny"}` is
accepted from the user only. Approvals expire (default 30 minutes).

## Events

Every change is written to `agent_events` **in the same transaction** as
the change itself. Event ids are global and increasing; that id is the
resume cursor.

- `GET /bridge/events?after=<id>`: Server-Sent Events. Honours
  `Last-Event-ID`; a comment line every 15 s keeps the stream alive.
- `GET /bridge/events/poll?after=<id>&wait=25`: long-poll fallback that
  returns a JSON array.
- Event types: `message.created`, `message.delivered`, `message.failed`,
  `message.delta` (streaming text; not stored), `task.updated`,
  `approval.requested`, `approval.decided`, `agent.status`.

An agent only receives events of conversations and vaults it may read.
Streaming text arrives as `message.delta {message_id, offset, text}`; the
final message is stored, so a client that missed deltas reads the message
itself.

Phantom's interface receives the same events on its existing WebSocket
(`/api/v1/ws`) and refetches `messages?after_seq=` after reconnecting.

## Errors

The REST error body Phantom uses everywhere:
`{"error": {"code", "message", "details"}}`. Codes: `unauthorized`,
`permission_denied`, `not_found`, `conflict`, `invalid_value`,
`rate_limited`, `unavailable`.

## Reference client

`docs/examples/bridge_client.py` (written with the implementation): hello,
listen with resume, reply to messages, claim and complete a task.
