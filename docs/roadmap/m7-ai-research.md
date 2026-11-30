# M7 — Phantom Agent: AI-assisted security research

### AI — Research copilot [P2]

- [x] Provider abstraction for approved models, including user-configured endpoints where supported. — Adapters for Anthropic, OpenAI-compatible (OpenAI, DeepSeek, Ollama, LM Studio, any typed base URL) and others behind one runtime, with presets, secrets kept encrypted and an egress guard on every endpoint (`docs/agents/model-providers.md`; `test_provider_adapters.py`, `test_provider_api.py`, `test_provider_egress.py`, `test_provider_secrets.py`).
- [ ] Audit DeepWrap's code, licensing, model API compliance and suitability before reuse.
- [x] Provide per-vault AI conversations with explicit, user-selected research context. — Conversations belong to one vault; context is only what the user attaches (references, never content) plus the redacted workspace view when the conversation shares context (`docs/agents/model-providers.md`, What is shared; `test_bridge_messages.py`, `test_bridge_context.py`, `test_provider_runtime.py`).
- [ ] Build evidence-linked explanations, finding triage, report drafting and research summaries.
- [ ] Provide task plans, user-reviewable actions, tool activity, cancellation and transparent errors.
- [x] Let users choose which data is sent to an external provider; default to minimal, redacted context. — A backend preview of destination, context, references and functions must be confirmed before the first turn (`sharing_not_confirmed` otherwise); sensitive attachments are withheld unless sent with `share_sensitive`; the context view is MCP-redacted and binary fields replaced (`test_provider_runtime.py`).
- [ ] Keep model output distinct from observed facts; require evidence references and show uncertainty.
- [ ] Support bounded, approved assistance in isolated test environments; do not make unrestricted offensive automation a product capability.
- [ ] Evaluate hallucinations, evidence accuracy, permission compliance and prompt-injection resistance using controlled fixtures.
- [x] Add model selection, token budgets, usage metrics, per-task cost estimation and opt-out controls. — Per-conversation model, per-conversation and per-day token budgets (`budget_exceeded` before the model is called), usage by provider, day and conversation with estimated cost in Settings, and providers can be disabled or removed (`test_provider_runtime.py`, `test_provider_api.py`).
- [x] Make AI optional: the core workspace remains usable without a model connection. — Every module works with no provider or agent connected; agents and providers are added from AI & Agents only when wanted, and the backend and interface suites run without any model.

### AGENT-UX — Workspace [P2]

- [x] Dedicated Agent page using the established Phantom design system. — The Agent page (`/agent`, G A) with conversations sidebar, thread, composer, tool steps and approvals, built from the shared components and tokens (`components/agent/`).
- [ ] Research context picker, task history, activity timeline and evidence panel. — *Progress:* attachments chosen in the composer as context, tasks with their history, and tool steps as the activity timeline; a dedicated evidence panel is open.
- [x] Approval inbox with requested action, target, permission basis and scope summary. — Approval cards show the operation, its masked arguments, the objects it touches, the grant it relies on and the vault's scope in one line (`PAgentApproval.vue`, `approvalScope.spec.ts`), waiting in the conversation and in Open work until the user decides.
- [x] Visible budget, model, task status, cancellation and review-required indicators. — The Agent page head shows a provider conversation's tokens today and in the conversation against its budgets (warning near and past them), the model choice, task status with pause, resume and cancel, and pending approvals in Open work (`PAgentBudget.vue`, `budget.spec.ts`).
- [x] Persist reviewed findings and notes through shared services instead of hidden agent-only state. — Agents create and change findings, notes, reports and files through the same services as the interface (MCP tools and provider functions), stamped `actor: agent` and visible in the same pages and histories (`test_mcp.py`, `test_provider_functions.py`).

**Exit gate:** The copilot can help researchers interpret authorized data and produce reviewable evidence-linked outputs. Tests demonstrate that untrusted content cannot grant permissions, access unrelated workspaces or trigger unauthorized external actions.
