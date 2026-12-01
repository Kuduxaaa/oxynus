# M8 — Enterprise research capabilities

### TEAM — Organizations & collaboration [P3]

- [ ] Organization, workspace, team, membership and engagement ownership models.
- [ ] Role-based permissions, custom roles, invitations, access expiration and least-privilege defaults.
- [ ] Shared findings, notes, report review, assignments, comments and mentions.
- [ ] Conflict resolution, revision history and controlled sharing of selected evidence.
- [ ] Tenant isolation across database, storage, cache, queues, credentials and logs.
- [ ] Offboarding, data export and organization deletion workflows.

### GOV — Governance & risk management [P3]

- [ ] SSO via OIDC/SAML; evaluate SCIM and directory synchronization based on customer demand.
- [ ] Organization policy profiles and engagement-specific permission overrides within approved boundaries.
- [x] Append-only or tamper-evident audit logs with export, search and actor attribution. — The agent audit trail (actor, agent, token, transport, vault, operation, grant, outcome) is sealed every minute in hash-chained blocks; verification names the first changed, removed or back-dated block; retention removes whole sealed blocks only; the head hash is shown to keep outside Phantom; JSON lines export with seals and row digests; filtered by agent, vault and outcome in Activity (`app/core/audit_chain.py`, `app/services/agents/audit_seals.py`, `test_audit_integrity.py`, `auditIntegrity.spec.ts`; docs/reference/audit.md).
- [x] Finding ownership, remediation SLA, exceptions, risk acceptance and approval workflows. — Findings have an assignee (ownership); a remediation due date follows severity (7, 30, 90, 180 days) when validated or reported and can be changed, with an overdue mark and filter; a risk acceptance (exception) records the reason, the approver and an expiry within a year, is user only, keeps the finding from counting as overdue while in force and is recorded in the history (`app/core/findings/remediation.py`, `test_finding_remediation.py`, `remediation.spec.ts`; docs/guides/findings.md, Remediation). Approvals are recorded by the approver's name; multi-person approval waits for team accounts (TEAM).
- [x] Executive reporting: trends, remediation progress, coverage, scope and risk summaries. — Every vault overview has an executive summary computed from its records: a severity-weighted risk score with open findings per severity, overdue and accepted findings, resolved share and median days to fix, targets tested in 30 days and never tested, a twelve-week opened and resolved trend, scope rules; downloadable as a Markdown status document (`app/services/executive_summary.py`, `test_executive_summary.py`, `executive.spec.ts`; docs/guides/executive-summary.md). The executive view of reports stays the client-facing form.
- [x] Compliance-oriented report mappings for OWASP, PCI DSS and other relevant frameworks; do not claim certification or compliance from mappings alone. — A finding's CWE maps to its OWASP Top 10:2021 category (OWASP's published CWE lists, each CWE in one category) and, where the category names a PCI DSS v4.0 6.2.4 attack type, to that requirement worded as "Related"; shown in the finding panel (`standards` on the finding API) and under each finding's references in Markdown and HTML exports, documented as cross-references only (`app/core/findings/standards.py`, `test_finding_standards.py`; docs/guides/findings.md, Standards).
- [x] Data residency, retention, encryption and access logging requirements. — docs/reference/data-handling.md states where each kind of data lives on a workstation and a server (residency is where it runs; nothing goes to the authors), every retention rule, encryption in transit and of secrets at rest (Fernet with the configuration key) with disk encryption named as the operator's part, and what is logged (sealed audit trail, engagement decisions, finding history, masking).
- [x] Incident handling, access revocation, backup verification and disaster recovery exercises. — docs/reference/incident-runbook.md: emergency stop, what to revoke or rotate for each exposure, checking the audit trail, `phantom verify <archive>` (complete dump, readable files, key present, SHA-256; run with backup and restore in CI), and a recovery drill with the checks that prove it worked.

### DEPLOY — Deployment options [P3]

- [x] Document local, self-hosted and optional managed deployment models. — docs/guides/deployment-models.md compares the workstation and the self-hosted server (database, address, sign-in, proxy, updates, backups, where data lives) and states that no managed service is offered and what one would require; setup in docs/getting-started.md and docs/guides/deploy.md (en and ru).
- [ ] Support approved private execution environments with scoped identities and restrictive network policies.
- [ ] Implement job ownership, resource quotas, fair scheduling and observable resource consumption.
- [x] Require tenant and network isolation before any multi-tenant execution is exposed publicly. — No multi-tenant or hosted execution is exposed: every deployment runs one installation for its owner; docs/guides/deployment-models.md records that a managed offering needs organisations, per-customer isolation across database, files, queues, credentials and logs, and an operations team first.
- [ ] Provide health checks, metrics, tracing, upgrade/rollback paths and backup/restore instructions. — *Progress:* health endpoint and container health checks; Prometheus metrics at `/system/metrics` (`test_metrics.py`); `phantom update` backs up first and records the commit it replaces, `phantom version` and `phantom rollback [commit]` (images labelled with their commit); `phantom backup` / `phantom restore` checked end to end in CI (docs/guides/deploy.md). Distributed tracing is not provided yet.
- [x] Evaluate private storage and regional deployment only against customer requirements. — Evaluated: self-hosting already gives private storage and the region of the operator's choice (docs/guides/deployment-models.md, docs/reference/data-handling.md); a managed regional offering is not pursued until a customer requires it.

### CONNECT — Business & engineering integrations [P2/P3]

- [ ] GitHub / GitLab: link findings to authorized repositories and synchronize explicitly selected issues.
- [ ] Jira / Linear: create or update remediation tickets after user review.
- [ ] Slack / Microsoft Teams / email: scoped notifications with redacted payloads. — *Progress:* webhooks post to Slack, Microsoft Teams and Discord incoming webhooks as one masked line per subscribed event, filtered by event and vault (docs/guides/webhooks.md, Chat formats; `test_webhooks.py`); email is not available yet.
- [ ] CI/CD: ingest approved security results and report regression status through documented interfaces.
- [ ] SIEM / vulnerability management: structured, authenticated export and ingestion adapters.
- [x] Webhooks: signature verification, replay protection, retries, event filtering and delivery logs. — Settings › Webhooks: documented events filtered per webhook and vault, masked payloads, HMAC-SHA256 over timestamp and body with a five-minute window and a delivery id for replay protection, retries after 1 m, 5 m, 30 m, 2 h and 6 h, a delivery log with send again and ping, secrets encrypted and shown once, https to other machines and confirmed local receivers through the egress guard (`app/core/webhooks`, `app/services/webhooks`, `test_webhooks.py` against a real receiver, `webhooks.spec.ts`; docs/guides/webhooks.md).
- [ ] Optional standards-based integrations for approved external evidence, asset inventories and compliance workflows.

**Exit gate:** Independent security review of tenant isolation, access control, secrets, audit and disaster recovery. No shared hosted release before isolation and abuse-prevention controls are verified.
