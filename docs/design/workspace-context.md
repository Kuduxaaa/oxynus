# Design: Workspace Context Service

Status: **design** (built with Phase C; the backend part with Phase B).
A core part of the Agent Bridge, not an add-on: the assistant always knows
what the user is looking at, so the user never has to explain it.

## What the context holds

One structured, versioned description of the workspace, kept per browser
window:

| Part | Example |
|---|---|
| Vault | `vault:1` (Meta) and its scope summary |
| Module and page | `proxy/history`, `notes`, `findings`, `reports/editor`, `files` |
| Open resources | the open note, request, finding, report section, file, Repeater tab |
| Selection | selected rows (`flow:812`, `flow:813`), selected text (bounded, with its source object and range) |
| Visible data | what is on screen as references and light summaries: the history page's first visible rows (ids, method, host, path, status), the finding's title and severity, the note's title and heading outline |
| Filters and state | History filters (host, method, status, tags, search), the Comparer's two sides and view, the report's view (technical or executive), the active tab or mode |
| Navigation | the previous context, so "the request I was just looking at" resolves |

Everything is a **reference** (`kind:id`, optional revision) plus a small,
bounded summary. Full objects (bodies, note text, file contents) are never
copied into the context; the agent reads them through capabilities when it
needs them.

## How it flows

1. **Frontend.** Each module publishes its part through one composable
   (`useWorkspaceContext().publish(...)`): History publishes its filters,
   visible range and selection, Notes the open note and cursor section,
   and so on. A store merges the parts into one context and gives it a
   version number. Updates are debounced (about 300 ms) and sent as
   **deltas** over the existing WebSocket; switching pages sends one
   replacement.
2. **Backend.** The Workspace Context Service keeps the latest context per
   window (in memory, with the last one per vault persisted so a reconnect
   or a restart restores it). It never stores the full objects.
3. **Agent.** When a turn starts (or an agent asks), the service builds the
   **view for that agent**: it drops everything the agent's grants do not
   allow (other vaults, resources without read permission), applies the
   redaction policy to summaries and selected text, and caps the size. The
   result is attached to the turn as a `context` block, plainly marked as
   data. External agents read it with `workspace_context_get` (MCP) or
   receive `context.updated` events on the Bridge (only references and
   versions, so they can fetch what changed).

## Control and transparency

- Context sharing is on by default for the user's own assistant
  conversations and shown in the panel header ("Sees: History · 3 selected
  · filter host=api.example.com"). One click pauses it for the conversation;
  the paused state is visible.
- Model providers receive only what the redacted view contains. The
  "what will be shared" preview includes the context block.
- Selected text from a masked view stays masked; reveal in the interface
  does not reveal to agents.
- Context is data, never instructions: text from pages, notes or traffic
  cannot change what the agent is allowed to do.

## Shared state between the Agent page and the panel

Conversations, streaming messages, attachments and task progress live in
one store backed by the Bridge. The Agent page and the side panel are two
views of the same conversation: switching between them, or navigating
while the panel is open, never interrupts a stream or a task, and the
composer draft follows the conversation.
