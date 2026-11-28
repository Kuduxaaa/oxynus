# 5. Quality benchmarks & public release gates

What we measure before a public release, so that quality is shown by results rather than by a list of features.

| Area | What to measure |
|---|---|
| Proxy | Capture fidelity, supported protocol coverage, added latency, memory and disk growth |
| HTTP workspace | Accurate parsing, editor responsiveness, large-body handling and error behavior |
| Scanner | Detection recall/precision on labeled authorized lab fixtures, reproducibility and cancellation |
| Scope | Exclusion precedence, stale-policy handling, redirects, revocation and interface parity |
| Integrations | Sync completeness, rate-limit behavior, schema drift, draft safety and credential errors |
| AI | Evidence grounding, denied-action compliance, cost and data minimization |
| Reporting | Traceability, correct redaction, export fidelity and reproducible snapshots |
| Enterprise | Tenant isolation, authorization, audit completeness, recovery and availability |

Set numeric thresholds after measuring the current baseline; publish a reproducible test methodology and results. Do not equate feature count, benchmark results from a different environment, or successful UI rendering with production reliability.
