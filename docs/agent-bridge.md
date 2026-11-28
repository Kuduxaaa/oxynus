# Agent Bridge

Status: **design**. Phases A (identity, tokens, permissions), B (protocol,
conversations, tasks, events), C (workspace and side panel) and D (cloud
providers and function calling).

The Agent Bridge lets people, external agents and model providers work in
the same vault: talk in persistent conversations, hand over tasks, attach
research objects, and act through Phantom's own services under one
permission system. It runs inside the Phantom backend; there is no
separate service or cloud dependency.

## Components

| Component | Where | Responsibility |
|---|---|---|
| Authentication | `api/agent_auth.py`, `core/agents/tokens.py` | bearer tokens on MCP and Bridge routes (`agent-authentication.md`) |
| Agent registry | `models/agent.py`, `services/agents/registry.py` | stable agent identity, declared vs granted capabilities, status |
| Permissions | `core/agents/permissions.py` | grant sets, `require()`, the principal context (`agent-permissions.md`) |
| Capability registry | `agents/registry.py` | one list of operations (the MCP tools) with schema, annotations and `requires`, dispatched by MCP, the Bridge and providers alike |
| Conversation service | `services/bridge/conversations.py` | conversations and messages, idempotency, delivery state |
| Task service | `services/bridge/tasks.py`, `core/agents/tasks.py` | task state machine, leases, retries, timeouts, recovery |
| Approval service | `services/bridge/approvals.py` | human decisions on operations that need them |
| Event log and streaming | `models/bridge.py` (`agent_events`), `api/v1/bridge/events.py` | durable ordered events, SSE with polling fallback |
| Provider adapters | `agents/providers/*` | OpenAI-compatible, Anthropic, Gemini; streaming and tool calls in one internal format (`cloud-providers.md`) |
| Audit | `agent_audit` | who did what, where, with what outcome |

MCP stays the standard interface to Phantom's tools and resources. The
Bridge API adds what plain MCP does not reliably give: server-initiated
messages, durable conversations and tasks, and streaming to the agent.

## Connection modes

**A. External MCP agent** (Claude Code, Codex, custom agents). Connects to
`/mcp` with a token. Agents that speak only MCP tools can use the Bridge
through tools (`bridge_inbox`, `bridge_reply`, `task_claim`,
`task_update`) and, on protocol versions that support it, the
`phantom://bridge/inbox` resource subscription. The interface states the
limitation plainly: "MCP only: checks for messages, no push".

**B. Cloud or local model provider.** Phantom calls the provider itself,
streams the answer into the conversation and runs approved function calls
through the capability registry. Providers: OpenAI, Anthropic, DeepSeek,
Gemini, any OpenAI-compatible endpoint, Ollama and LM Studio.

**C. Remote Agent API.** The versioned Bridge API, for agents running
elsewhere. **Off by default.** When enabled it is reached only through an
explicitly configured secure channel (a tunnel or outbound relay the user
sets up); the proxy listener, the database and the user-facing REST API are
never exposed through it. Remote MCP needs standard OAuth (audience-bound
tokens, authorization server metadata); this mode ships after the local
modes and is documented separately when it does.

## What the agent sees of the page

The side panel can share **the current view** with the conversation: the
module, the vault and references to the objects selected there (`flow:12`,
`finding:4`, `file:9`). Only references are sent, and only while the
"Share this view" switch is on. The agent resolves each reference through
its own grants, so seeing the page never bypasses permissions.

## Documents

- `agent-authentication.md`: tokens, identity, MCP authentication.
- `agent-permissions.md`: grants, enforcement, hard rules.
- `agent-protocol.md`: Bridge API, messages, events, tasks, approvals.
- `cloud-providers.md`: adapters, secrets, egress guard, usage.
- `design/agent-workspace.md`: the Agent page and the global panel.
