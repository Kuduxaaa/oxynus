# Phantom documentation

| Document | Covers |
|---|---|
| [research-framework.md](research-framework.md) | The architectural philosophy Phantom is built towards: the Research Abstraction Layer and how vaults, assets, targets and findings fit together |
| [PhProxy_Guide.md](PhProxy_Guide.md) | The intercepting proxy: running it in the workstation or as `ph proxy`, its modules, what is captured and how it is displayed, CA setup and security notes |
| [capture.md](capture.md) | Capture filters, per-body and in-flight memory limits, history retention, pruning and storage statistics |
| [websocket.md](websocket.md) | WebSocket sessions: what is recorded per message, limits, frame API and export, MCP tools, HAR `_webSocketMessages`, retention |
| [comparer.md](comparer.md) | Comparer: working and saved comparisons per vault, flows by reference (missing when deleted), Split / Unified / Bytes views, masking, limits, REST, events, MCP tools and note references |
| [repeater.md](repeater.md) | Persistent Repeater: tabs per vault, drafts and targets, sending through the replay path, revision history, cancellation, limits, REST, events and MCP tools |
| [notes.md](notes.md) | Research notebook: Markdown notes per vault, folders, tags, `[[kind:id]]` references and backlinks, autosaved revisions, templates, search, portable Markdown export, events and MCP tools |
| [assets.md](assets.md) | Asset Intelligence: typed assets per vault with canonical keys, observations and provenance, review separate from computed scope, relations, history, sync from flows / targets / scans / findings, CSV / JSON / OpenAPI imports, exports, the bounded graph contract, events and MCP tools |
| [reports.md](reports.md) | Report Studio: templates, reports built from chosen findings and evidence by reference, sections, Markdown and printable HTML (PDF via print), executive and technical views, validation, review, snapshots, export redaction, events and MCP tools |
| [decoder.md](decoder.md) | The offline Decoder (encodings, compression, hashes, step chain) and Token Inspector (JWT claims and expiry, signatures never verified) |
| [accessibility.md](accessibility.md) | What the interface does for keyboard, screen reader, contrast and motion, how to test it, known gaps. |
| [proxy-protocols.md](proxy-protocols.md) | Protocol-level proxy behaviour (HTTP/1.x, CONNECT, WebSocket, HTTP/2 and HTTP/3 gaps) and the full intercept reference |
| [agent-bridge.md](agent-bridge.md) | The Agent Bridge: components, connection modes and phases (A implemented, B implemented backend only, C and D design), Phase B deferred work |
| [agent-authentication.md](agent-authentication.md) | MCP personal access tokens (format, hashing, rotation, revocation), the user-only Connections API, agent identity and status, development mode |
| [agent-permissions.md](agent-permissions.md) | Resources, actions, presets, the requirement of every MCP tool, vault isolation, secret reveal, hard rules and the audit trail |
| [agent-protocol.md](agent-protocol.md) | Bridge protocol (Phase B): identity and grants, handshake, messages and delivery, streaming, task states and leases, approvals, events (SSE, polling, WebSocket forwarding), recovery and authorization rules, errors |
| [agent-protocol-routes.md](agent-protocol-routes.md) | Every Bridge route with its body and answer; object shapes |
| [examples/bridge_client.py](examples/bridge_client.py) | Reference Bridge client (stdlib + httpx): hello, SSE with resume, replies, tasks, polling |
| [design/workspace-context.md](design/workspace-context.md) | Workspace Context Service: what the interface publishes over the WebSocket, what each agent receives (grants, redaction, sharing, untrusted) |
| [mcp.md](mcp.md) | The built-in MCP server at `/mcp`: connecting agents with a token, migrating existing setups, the stdio bridge, the tools it exposes and its safety model |
| [models.md](models.md) | Every database model, with fields, relationships, enums, and whether it is exposed through the API yet |
| [Template_Development_Guide.md](Template_Development_Guide.md) | Writing YAML detection templates (signatures): requests, matchers, extractors, variables and DSL, payload attacks |
| [roadmap/](roadmap/) | The roadmap split by area: status, verification log, parity matrix, milestones M0–M9; [ROADMAP.md](../ROADMAP.md) is the index |
