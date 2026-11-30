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
- [ ] Make AI optional: the core workspace remains usable without a model connection.

### AGENT-UX — Workspace [P2]

- [ ] Dedicated Agent page using the established Phantom design system.
- [ ] Research context picker, task history, activity timeline and evidence panel.
- [ ] Approval inbox with requested action, target, permission basis and scope summary.
- [ ] Visible budget, model, task status, cancellation and review-required indicators.
- [ ] Persist reviewed findings and notes through shared services instead of hidden agent-only state.

**Exit gate:** The copilot can help researchers interpret authorized data and produce reviewable evidence-linked outputs. Tests demonstrate that untrusted content cannot grant permissions, access unrelated workspaces or trigger unauthorized external actions.
