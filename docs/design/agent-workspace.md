# Design: Agent workspace and side panel

Status: **design** (Phase C). Interface for the Agent Bridge
(`../agent-bridge.md`).

The goal is an assistant that feels part of Phantom the way Copilot feels
part of GitHub: one place to hold longer conversations, and a panel that is
there on every page, sees what the user is looking at (by reference, with
permission) and can act through the same services as the user.

## Who and when

A researcher in the middle of an engagement: reading a request in History,
iterating in Repeater, writing a note, triaging a finding. They want to ask
"what is odd about this response?", hand over "summarise today's traffic
for api.example.com into a note", or approve a step an agent wants to take,
without leaving the page.

## Agent page (`/agent`, rail item "Agent", G A)

Three columns, the same proportions as Notes:

- **Sidebar**: New conversation; agent selector (connected agents and
  configured providers, each with a status dot from real activity);
  search; Pinned; conversations of this vault by recency; Archived; a
  Connected agents group at the bottom with status and protocol limits
  ("MCP only: checks for messages").
- **Conversation**: messages as a calm column (max ~760 px), not chat
  bubbles. User messages are quiet surfaces, agent messages plain text
  with Markdown, highlighted code blocks with Copy (the note renderer and
  code block components), research references as the existing chips that
  open their module, tool activity as collapsed one-line rows ("Read
  request #812 · 3 ms") that expand to the arguments and a redacted
  result, progress lines for tasks, errors with Retry, and **approval
  cards**: the operation in plain words, what it touches, the grant it
  relies on, Approve and Deny.
- **Composer** at the bottom: multiline (CodeMirror in source mode, so
  `[[` mentions and `/` commands come for free), drag and drop
  attachments (become vault files and are attached by reference), agent and
  model picker, context picker (attach the current selection, a note, a
  finding, a file), Send (Enter), new line (Shift+Enter), Stop while
  streaming (Escape).

Streaming text renders as it arrives with a thin vermillion caret; when a
message completes, nothing jumps.

## Global panel

A collapsible right panel available on every page (Ctrl+J, a rail button,
the palette). It holds one conversation at a time with the same message
list and composer in a narrower measure, and is resizable and remembered
like other panels.

- **Workspace context** ([Design: Workspace Context Service](workspace-context.md)): the assistant always
  knows the vault, module, open resources, selection, visible data and
  filters, as references filtered by the agent's grants and redacted. The
  header shows what it sees ("History · request #812 · 3 selected"); one
  click pauses sharing for the conversation.
- **One conversation, two views**: the Agent page and the panel share the
  same store; switching between them or navigating never interrupts a
  stream, a task or the composer draft.
- **Attach to conversation**: a shared contextual action in the text
  selection menu, the History row menu, the request panel, the note row
  menu, the finding inspector, Report Studio and Files. It adds a reference
  chip to the composer.

## States

Empty (no agents configured): explain the two ways (connect an external
agent with a token, or add a provider) with buttons to Settings →
Connections. Disconnected agent: the composer still accepts messages; they
show as queued and send when the agent returns. Failed delivery: the
message shows failed with Retry. Provider errors: plain reason (rate
limited, key rejected, context too long) and what to do.

## Visual language

Kuro tokens only. Agent identity is shown with a small monogram tile and
the agent's name, never brand logos. Vermillion is reserved for the
streaming caret, primary actions and approval highlights. Tool activity
and progress are mono and quiet. Motion: messages fade up 6 px on arrival
(reduced motion: none); the panel slides like the side panels.

## Keyboard

Ctrl+J toggle panel; G A open the page; Enter send; Shift+Enter newline;
Escape stop; Ctrl+K palette commands for "New conversation", "Attach
selection", "Share this view".

## Backend contract (Phase B, implemented)

What the interface builds on ([Agent Bridge protocol](../agents/bridge-protocol.md),
[Agent Bridge routes](../agents/bridge-routes.md)):

- Sidebar: `GET /bridge/conversations?vault_id=&search=&pinned=&archived=`
  (pinned first, by last message); `POST /bridge/conversations`;
  `PATCH /bridge/conversations/{id}` for rename, pin, archive and the
  context-sharing switch; agents from `GET /connections/agents`.
- Conversation: `GET …/messages?after_seq=` (gapless `seq`; refetch after a
  reconnect), `POST …/messages` with an `Idempotency-Key` generated per
  composer send (a retried request never duplicates), `delivery` for the
  queued / failed states, `POST /bridge/messages/{id}/retry` for Retry.
- Live: the existing WebSocket delivers `bridge.conversation`,
  `bridge.message`, `bridge.delta` (`{message_id, offset, text}` for the
  streaming caret), `bridge.task`, `bridge.approval`, `agent.status` and
  `context.updated`, each with the full object; one store serves the page
  and the panel.
- Tasks and approvals: `GET /bridge/tasks?vault_id=&conversation_id=`,
  cancel / pause / resume; approval cards from `approval_request` messages
  and `GET /bridge/approvals?vault_id=&state=pending`, decided with
  `POST /bridge/approvals/{id}`.
- Workspace context: publish with the WebSocket `context` op
  ([Design: Workspace Context Service](workspace-context.md)); the header reads the
  user's own view from `GET /bridge/context?window=`.
