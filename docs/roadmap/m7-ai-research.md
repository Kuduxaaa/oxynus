# M7 — Phantom Agent: AI-assisted security research

### AI — Research copilot [P2]

- [ ] Provider abstraction for approved models, including user-configured endpoints where supported.
- [ ] Audit DeepWrap's code, licensing, model API compliance and suitability before reuse.
- [ ] Provide per-vault AI conversations with explicit, user-selected research context.
- [ ] Build evidence-linked explanations, finding triage, report drafting and research summaries.
- [ ] Provide task plans, user-reviewable actions, tool activity, cancellation and transparent errors.
- [ ] Let users choose which data is sent to an external provider; default to minimal, redacted context.
- [ ] Keep model output distinct from observed facts; require evidence references and show uncertainty.
- [ ] Support bounded, approved assistance in isolated test environments; do not make unrestricted offensive automation a product capability.
- [ ] Evaluate hallucinations, evidence accuracy, permission compliance and prompt-injection resistance using controlled fixtures.
- [ ] Add model selection, token budgets, usage metrics, per-task cost estimation and opt-out controls.
- [ ] Make AI optional: the core workspace remains usable without a model connection.

### AGENT-UX — Workspace [P2]

- [ ] Dedicated Agent page using the established Phantom design system.
- [ ] Research context picker, task history, activity timeline and evidence panel.
- [ ] Approval inbox with requested action, target, permission basis and scope summary.
- [ ] Visible budget, model, task status, cancellation and review-required indicators.
- [ ] Persist reviewed findings and notes through shared services instead of hidden agent-only state.

**Exit gate:** The copilot can help researchers interpret authorized data and produce reviewable evidence-linked outputs. Tests demonstrate that untrusted content cannot grant permissions, access unrelated workspaces or trigger unauthorized external actions.
