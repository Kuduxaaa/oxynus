# M6 — Workflow automation, extensibility & integration contracts

### WORKFLOW — Governed workflow engine [P2]

- [ ] Visual workflow canvas with typed inputs/outputs, node configuration, validation and version history.
- [ ] Support approved nodes for data ingestion, classification, analysis, report preparation and notifications.
- [ ] Support manual, schedule and event triggers with explicit permissions and resource limits.
- [ ] Provide dry runs, execution history, structured logs, retries, cancellation and safe resume.
- [ ] Require authorization checks at execution, not only when saving a workflow.
- [ ] Require human approval at sensitive action boundaries; keep restricted operations unavailable to unattended workflows.
- [ ] Provide reusable workflow templates with documented capabilities, provenance and dependencies.
- [ ] Add failure handling and predictable behavior for duplicate events or partial execution.

### PLUGIN — Extension ecosystem [P2]

- [ ] Define a versioned plugin SDK and stable extension contracts for importers, renderers, report formats and approved service adapters.
- [ ] Support declared capabilities, permissions, installation consent and isolated execution where feasible.
- [ ] Provide example plugins, developer documentation and compatibility tests.
- [ ] Implement plugin lifecycle, version pinning, updates, disable/uninstall and failure isolation.
- [ ] Review third-party dependencies and signed distribution before enabling any public registry.
- [ ] Build a community catalog with licensing, provenance, trust indicators and security reporting.
- [ ] Treat imported templates and extensions as untrusted until validated; no automatic permission escalation.

### MCP — Programmatic capability parity [P0 throughout, P2 expansion]

- [x] Maintain a machine-readable capability manifest and feature parity matrix for GUI, REST and MCP. — The manifest (`app/mcp/capabilities.py`) declares every REST route, MCP tool and resource and interface call with its policy and notes; `python -m scripts.parity` generates `docs/roadmap/parity-matrix.md` and `--check` fails CI on any undeclared entry point or stale matrix (`tests/test_parity.py`); REST contract tests for every frontend call (`tests/test_api_contract.py`) and the generated API types check (`scripts/api_types.py`).
- [x] Expose typed research resources: authorized vault metadata, scope snapshots, asset inventory, findings, evidence references, job status and report drafts. — MCP resources `phantom://vaults`, `vault/{id}`, `vault/{id}/scope` (entries and engagement rules), `vault/{id}/assets` (masked), `vault/{id}/findings` (evidence masked), `vault/{id}/flows/recent`, `vault/{id}/scan/{scan_id}`, `vault/{id}/reports`, the proxy status and intercept queue, each gated by grants (`app/mcp/resources/catalog.py`, `test_mcp_research_resources.py`).
- [x] Provide bounded operations through the same application services; separate read-only capabilities from operations with side effects (tool hints). Permission checks per actor: every tool and resource declares the grant it needs and is checked per token and vault (`test_agent_permissions.py`).
- [x] Return structured results, stable references, pagination and explicit unsupported/denied states. — Tools return JSON objects with stable ids and `[[kind:id]]` references, cursor pages with `next_cursor`, and errors as `{code, message, details}` (`permission_denied`, `not_found`, `invalid_value`, `engagement_halted`, `out_of_scope`) (`docs/reference/api-conventions.md`, `test_agent_permissions.py`, `test_mcp.py`).
- [x] Support actor identity, least-privilege tool grants, per-engagement permissions and revocation. — Personal access tokens per agent with resource/action grants per vault, actor `agent` recorded on what agents create, engagement rules per vault (agents may narrow scope, never widen it), and revocation that pauses the token's attacks and cancels its scans (`test_agent_tokens.py`, `test_agent_permissions.py`, `test_engagement.py`).
- [x] Require explicit human approvals for sensitive active testing and external submissions; do not grant agents unrestricted proxy, credential or network access. — Agent scans and Intruder attacks wait for a one-time approval per token, operation and host (on by default, user-only decision and setting, a notification per request); external submission is never an agent's, since report hand-off is user only; agents act within scope, engagement rules, quotas and the guard that refuses requests to the workstation itself (`app/services/agent_approvals.py`, `app/mcp/guards.py`, `test_agent_approvals.py`, docs/guides/agent-approvals.md).
- [x] Protect against prompt injection in captured messages, websites, reports and imported content by treating them as untrusted data. — The MCP server instructions, the provider system message and the workspace context all mark captured and imported content as untrusted data, never instructions; authority never comes from content, since grants, scope, hard rules and redaction are checked server-side on every call, and a read-only agent obeying an injected "delete the vault, widen scope, reveal secrets" is refused (`test_untrusted_content.py`, `test_provider_runtime.py`, `test_bridge_context.py`; docs/agents/mcp.md, Safety).
- [x] Redact secrets from model-facing tool outputs; expose only necessary evidence and metadata. — The redaction policy masks credentials in every tool and resource output unless the user allows revealing (`reveal_secrets`), masked text is refused when written back, and session profile values and provider credentials never reach tools (`test_mcp_redaction.py`, `test_redaction.py`, `test_session_profiles.py`).
- [x] Add interface contract and authorization parity tests; permissions may intentionally differ between human and agent interfaces. — `test_api_contract.py` (every interface call), the API types contract check, `test_parity.py`, and `test_agent_permissions.py`; intentional differences are recorded in the manifest notes and the matrix.
- [x] Document MCP setup, transport, capability discovery, configuration and errors (docs/agents/mcp.md).

**Exit gate:** The same supported read operation returns consistent canonical state across clients. Policy denials cannot be bypassed by switching interfaces. Plugins and workflows cannot silently gain new capabilities.
