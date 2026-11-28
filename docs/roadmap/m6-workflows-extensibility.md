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

- [ ] Maintain a machine-readable capability manifest and feature parity matrix for GUI, REST and MCP. — *Progress:* REST contract tests for every frontend call (`7fafb8f`, `tests/test_api_contract.py`); the generated matrix is in progress.
- [ ] Expose typed research resources: authorized vault metadata, scope snapshots, asset inventory, findings, evidence references, job status and report drafts.
- [x] Provide bounded operations through the same application services; separate read-only capabilities from operations with side effects (tool hints). Permission checks per actor remain open.
- [ ] Return structured results, stable references, pagination and explicit unsupported/denied states.
- [ ] Support actor identity, least-privilege tool grants, per-engagement permissions and revocation.
- [ ] Require explicit human approvals for sensitive active testing and external submissions; do not grant agents unrestricted proxy, credential or network access.
- [ ] Protect against prompt injection in captured messages, websites, reports and imported content by treating them as untrusted data.
- [ ] Redact secrets from model-facing tool outputs; expose only necessary evidence and metadata.
- [ ] Add interface contract and authorization parity tests; permissions may intentionally differ between human and agent interfaces.
- [x] Document MCP setup, transport, capability discovery, configuration and errors (docs/agents/mcp.md).

**Exit gate:** The same supported read operation returns consistent canonical state across clients. Policy denials cannot be bypassed by switching interfaces. Plugins and workflows cannot silently gain new capabilities.
