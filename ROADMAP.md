# Phantom Framework — Product & Engineering Roadmap

> **In umbris vigemus.**
>
> A local-first, extensible security research workstation for authorized bug bounty,
> penetration testing, application security and security teams.
>
> Burp-depth tooling, Obsidian-style research organization, visual intelligence,
> and first-class programmatic access for approved AI-assisted workflows.

**Revision:** 2026-11-27 · **Status:** Proposed roadmap / living document

## 1. Product direction

Phantom is not a collection of disconnected tools. It is a persistent research workspace where authorized assets, HTTP traffic, test runs, findings, evidence, notes and reports belong to the same engagement. GUI, CLI and MCP are clients of a common service layer, with permissions appropriate to each client.

This roadmap is feature-oriented. It does not prescribe a release date, estimate engineering effort or imply that every feature is required for a first public release. Prioritize complete vertical slices over a large number of unfinished screens. Keep the current open-source framework useful independently of optional hosted products.

Phantom is a security research workstation: proxy, scanner and findings in one
workspace, organised around **vaults** (one vault per program or engagement).

This file separates what exists from what is planned. Features that are not
built yet live here instead of being shown as working in the UI or README.

### Status conventions

- **BASE** — previously inspected implementation or maintainer-reported feature; current behavior still needs regression verification.
- **P0** — foundational or release-blocking work.
- **P1** — core research workflow / competitive desktop capabilities.
- **P2** — advanced research, extensibility and integrations.
- **P3** — optional hosted and enterprise capabilities.

All unchecked items are proposed work or verification tasks. Do not mark a feature complete based on a screenshot, an existing route, or an agent's claim alone. Track completion against the current commit, test results and documented limitations.

### Existing baseline (do not rebuild without a reason)

| Capability | Evidence / status |
|---|---|
| Python async core, FastAPI, SQLAlchemy models, Vue 3 frontend | Previously inspected GitHub source |
| CLI scanner, YAML signature parser/validator, DSL, matchers and extractors | Previously inspected source / README |
| Crawler, multi-step requests, concurrency and filtering | Previously inspected source / README |
| HTTP/HTTPS MITM proxy, CA management, WebSocket tunneling | Previously inspected source; latest behavior not independently tested |
| Vaults, scope models, findings, assets and UI component system | Previously inspected source; latest backend integration not independently tested |
| MCP server | In-process Streamable HTTP at `/mcp`; tools cover every REST operation through the same services (docs/mcp.md); no per-agent permissions yet |
| Redesigned Proxy History, Repeater, Timeline, Settings and message viewer | Latest screenshots; behavior not independently tested |
| HTTP/2, binary capture support and Botonomus | Maintainer-reported additions; compatibility and integration tests needed |

The last source snapshot previously inspected was [`27f10c8`](https://github.com/Kuduxaaa/phantom-framework/tree/27f10c8b8d690d8bb6b69a53eddb73e07897c66e). Local work may be substantially newer. Reconcile this baseline with the current working tree before implementation. Nuclei-style templates are not automatically full Nuclei compatibility; document supported syntax and versions.

## 2. Release sequence

| Milestone | Priority | Outcome |
|---|---|---|
| M0 — Core integrity | P0 | One reliable service layer, secure persistence, enforceable scope and real UI state |
| M1 — Proxy & HTTP workspace | P0/P1 | Daily-driver manual HTTP research, reliable capture and replay |
| M2 — Research utilities | P1 | Decoder, Comparer, token analysis, browser and session workspace |
| M3 — Scanner & asset intelligence | P1 | Measurable scanner quality, asset inventory and graph |
| M4 — Bounty workspace | P1/P2 | HackerOne and Bugcrowd program ingestion, scope changes and report lifecycle |
| M5 — Evidence & reporting | P1/P2 | Reproducible findings, notes and professional report delivery |
| M6 — Workflows & extensibility | P2 | Governed jobs, plugins and reusable research workflows |
| M7 — AI research copilot | P2 | Evidence-grounded assistance, bounded tool access and human review |
| M8 — Team & enterprise | P3 | Shared workspaces, governance, private execution and integrations |
| M9 — Distribution & ecosystem | P2/P3 | Stable releases, documentation, SDK and optional hosted services |

Milestones may overlap. Start read-only bounty provider integration early once the scope data model is stable; do not wait for all scanner enhancements. Build enterprise controls before opening any shared or hosted environment to customers.

---

## M0 — Core integrity, architecture & UX foundation

### CORE — Shared application services [P0]

- [ ] Inventory the current GUI, CLI, REST and MCP features; reconcile mock versus implemented behavior.
- [ ] Extract or consolidate shared domain services for vaults, assets, captures, scans, templates, findings and settings.
- [ ] Version public API contracts and use generated or validated frontend types.
- [ ] Define stable resource identifiers, pagination, filtering, sorting and structured errors.
- [ ] Implement explicit long-running job states: queued, running, paused where supported, cancelled, failed and completed.
- [ ] Add cancellation, timeout, retry, idempotency and restart recovery semantics.
- [ ] Stream real events and progress with reconnect/resume support; never simulate production activity.
- [ ] Provide consistent service health, capability discovery and diagnostic information.
- [ ] Introduce database migrations, transactional writes and backward-compatible project upgrades.
- [ ] Store binary artifacts separately from metadata; provide integrity checks and bounded storage.
- [ ] Define retention, deletion, archival, backup and restore policies.
- [ ] Add per-vault isolation and prohibit accidental cross-vault data access.

### POLICY — Authorization & research scope [P0]

- [ ] Separate asset discovery, explicit testing authorization, scope membership and bounty eligibility in the data model.
- [ ] Support typed scope entries: host/domain, URL/path, IP/CIDR, application identifiers and other platform-specific asset types.
- [ ] Preserve exact provider rules, exceptions, restrictions, effective dates and provenance.
- [ ] Normalize domains, internationalized names, IPs, ports and URLs without silently widening scope.
- [ ] Apply explicit exclusions before allowances and reject ambiguous authorization.
- [ ] Re-evaluate authorization on destination changes, redirects and newly resolved endpoints.
- [ ] Define permitted operations, test windows, request budgets and engagement-specific rules.
- [ ] Enforce controls at the backend execution boundary for every relevant interface, not only in the frontend.
- [ ] Prevent automatic expansion of active testing permission from discovered assets or imported traffic.
- [ ] Treat provider scope changes, stale rules and expired authorization as explicit events requiring revalidation.
- [ ] Provide an immutable-enough audit trail of authorization decisions, actor, policy version and outcome.
- [ ] Add an emergency stop, revocation propagation and safe cancellation for running jobs.
- [ ] Ensure capture, read-only inspection and active testing are distinct permissions.

### SECURITY — Product hardening [P0]

- [ ] Default local services to loopback, authenticate any intentionally exposed control plane and prevent open-proxy operation.
- [ ] Verify upstream TLS by default; surface exceptions clearly and restrict them to deliberate, authorized configuration.
- [ ] Protect CA private keys with restrictive permissions; export only public CA certificates.
- [ ] Store API tokens and credentials in an OS keychain or encrypted secret store; use secret references in records.
- [ ] Mask credentials, cookies, authorization headers and sensitive fields in views, logs, previews and exports.
- [ ] Require explicit reveal and distinguish display masking from data encryption and actual deletion.
- [ ] Isolate untrusted content previews from application privileges, scripts and external resource loading.
- [ ] Apply bounds to request bodies, decompression, parsing, files, queues and background resources.
- [ ] Add dependency scanning, secret scanning, SBOM and release integrity checks.
- [ ] Define a security disclosure policy and document the supported deployment threat model.

### UX — Phantom design system [P0/P1]

- [ ] Preserve the current black/neutral Phantom visual identity and vermillion Torii mark.
- [ ] Consolidate theme tokens, spacing, typography, focus styles, semantic colors and iconography.
- [ ] Validate contrast, font rendering, keyboard navigation and accessibility across all states.
- [ ] Use restrained rounded controls and panels; favor legibility over excessive density or decoration.
- [ ] Implement resizable/collapsible panes, persisted layout preferences and compact workspace tabs.
- [ ] Build a consistent command palette, shortcut registry and contextual actions.
- [ ] Standardize virtualized tables, filters, sorting, loading, errors, empty states and confirmations.
- [ ] Provide accessible light/dark or additional themes if supported by the design system, without hardcoded colors.
- [ ] Use motion only when it improves clarity; respect reduced-motion preferences.
- [ ] Keep actual service state visible through compact indicators and diagnostics rather than decorative status elements.

**Exit gate:** Real backend data is the source of truth. Authorization, isolation, migrations, cancellation and secret-redaction tests pass. No fake enabled controls or simulated scan progress remain in release-ready screens.

---

## M1 — Proxy & HTTP workspace

### PX — Proxy service & capture [P0/P1]

- [ ] Verify HTTP/1.1 and HTTP/2 behavior, connection reuse, streaming and protocol negotiation.
- [ ] Validate HTTP CONNECT, TLS interception, CA installation and certificate errors.
- [ ] Provide configurable listener interface, port, lifecycle and public CA download in Proxy Settings.
- [ ] Keep proxy start/stop distinct from interception enable/disable.
- [ ] Verify binary capture, multipart bodies, large transfers and compressed responses (gzip, deflate, Brotli, Zstandard).
- [ ] Store original captured bytes separately from decoded/pretty representations; indicate truncation and decoding failures.
- [ ] Verify WebSocket capture including directional frame metadata, binary frames and session history.
- [ ] Document unsupported transport features; evaluate HTTP/3/QUIC and gRPC compatibility separately.
- [ ] Add capture inclusion/exclusion settings, bounded buffering, disk limits and retention controls.
- [ ] Support per-vault capture assignment, session labels, bookmarks and annotations.

### HISTORY — Traffic explorer [P1]

- [ ] Virtualized DataTable with server-side filtering, sorting, pagination and live updates.
- [ ] Configurable columns, resizing, ordering, hiding, persisted layouts and keyboard navigation.
- [ ] Search by host, path, method, status, content type, time, tag and supported message content.
- [ ] Saved filters, quick filter presets, multi-selection and batch organizational actions.
- [ ] Optional in-scope highlighting (off by default); do not conflate visual highlighting with enforcement.
- [ ] Host list/tree, host counts, search, expand/collapse, and responsive scrolling.
- [ ] Context menu: inspect, bookmark, annotate, copy sanitized URL/cURL, export, associate with finding, compare, and open in the appropriate authorized workspace.
- [ ] HAR import/export with validation, optional sensitive-field redaction and clear limitations.
- [ ] Timeline with zoom, time-range filtering, request count, status distribution and latency summaries.

### EDITOR — Universal HTTP message viewer [P1]

- [ ] Reuse one message viewer across History, Intercept, Repeater, Findings, Reports and other modules.
- [ ] Clear separation between Request and Response with adjustable split, side-by-side or stacked layout.
- [ ] Raw, Pretty, Headers, Cookies, Params, Hex and safe Preview modes where applicable.
- [ ] Syntax highlighting, line numbers, folding, search, word wrap and copy/export controls.
- [ ] JSON, XML, HTML, form data, multipart and text formatting; do not silently modify original evidence.
- [ ] Image preview, binary metadata, byte size and original-body download with explicit confirmation where sensitive.
- [ ] Distinguish editable messages from read-only captured evidence.
- [ ] Show decoding pipeline, original/decoded sizes and any unavailable content.
- [ ] Accessibility, large-body performance and secret-masking regression tests.

### REPEATER — Manual authorized request workspace [P1]

- [ ] Modern multi-tab layout with rename, reorder, duplicate, close/reopen and per-vault persistence.
- [ ] Request/response history, timing, cancellation, error states and per-tab settings.
- [ ] Safe URL, headers, parameters and body editing with consistent serialization.
- [ ] Preserve original captured requests and record edits as separate revisions.
- [ ] Provide comparison between response versions and notes linked to evidence.
- [ ] Apply the active engagement policy before sending; surface blocked requests without side effects.

### INTERCEPT — Traffic review [P1]

- [ ] Implement a clear pending-message queue with actual state synchronization.
- [ ] Review, edit, forward or drop authorized intercepted messages with explicit lifecycle feedback.
- [ ] Configure interception rules and distinguish request versus response interception.
- [ ] Define queue bounds, timeout behavior and safe release/stop behavior.
- [ ] Ensure no queued traffic crosses vault or actor boundaries.
- [ ] Add tests for race conditions, disconnect, cancellation and restart behavior.

**Exit gate:** Test against controlled local fixtures for HTTP/1.1, HTTP/2, binary and compressed bodies, certificate verification and WebSocket behavior. All enabled UI actions have real backend implementations; show explicit unsupported states where applicable.

---

## M2 — Research utilities & browser integration

### UTIL — Message and data utilities [P1]

- [ ] Decoder: common encodings, text/binary transformations, format detection and reversible transformation history.
- [ ] Comparer: text, bytes, headers and structured JSON differences with side-by-side and unified views.
- [ ] Token Inspector: offline JWT structure inspection, expiry and claim visualization; no secret guessing or automatic credential acquisition.
- [ ] Randomness Analyzer (Sequencer-style): statistical evaluation of authorized sample sets, confidence and clear interpretation limitations.
- [ ] HTTP Logger: distinguish tool-generated requests, browser traffic and scan activity by source.
- [ ] Request collections: organize, name, export and import reusable authorized request definitions.
- [ ] Intruder workspace: review existing bounded parameter-test capability, results presentation, pause/cancel, resource quotas and authorization controls; enable only after policy and rate-limit tests pass.

### BROWSER — Botonomus integration [P1]

- [ ] Audit the current Botonomus code and licensing before reusing it.
- [ ] Define a browser adapter with explicit user-granted sessions and permitted origins.
- [ ] Launch a dedicated research browser profile with the selected Phantom proxy configuration.
- [ ] Provide optional isolated browser contexts per vault and clear session ownership.
- [ ] Link observed navigation, network activity, screenshots and user-selected evidence to research records.
- [ ] Handle disconnect/reconnect, cleanup, profile deletion and certificate lifecycle.
- [ ] Support manual user interaction and review of browser activity; do not access unrelated profiles by default.
- [ ] Block unauthorized destinations and require review for actions with external effects.

### SESSION — Authenticated research [P1]

- [ ] Per-vault session profiles, user-provided test accounts and scoped cookie jars.
- [ ] Session expiry detection and visible authentication health.
- [ ] User-approved login/refresh workflows with secrets stored by reference.
- [ ] Multiple authorized test identities with clear isolation and role labels.
- [ ] Record reusable session steps without capturing plaintext credentials in project artifacts.
- [ ] Detect authentication failures and stop or request user intervention instead of retrying indefinitely.

**Exit gate:** Manual workflows operate reliably with controlled authenticated test applications; browser and session data never leak across vaults or into external AI services without consent.

---

## M3 — Scanner quality, reconnaissance & asset intelligence

### SCAN — Existing scanner evolution [P1]

- [ ] Preserve the existing DSL, crawler, signature engine, matcher and extractor implementations.
- [ ] Inventory supported template fields, matcher types, extractors, execution semantics and limits.
- [ ] Add a documented compatibility matrix for Phantom templates versus supported Nuclei-style syntax; reject unsupported fields clearly.
- [ ] Provide template schema validation, versioning, author metadata, tags and provenance.
- [ ] Implement real scan configuration, scheduling options, resource budgets, progress, cancellation and result persistence.
- [ ] Add signed or trusted template repository support with pinned versions and change review; never execute arbitrary imported code by default.
- [ ] Create deterministic test fixtures and lab benchmarks for detection coverage, false positives, false negatives, resource use and regression behavior.
- [ ] Add controlled authenticated and browser-aware crawling tests; verify SPA discovery and API metadata ingestion in owned labs.
- [ ] Distinguish observed evidence, suspected findings and validated findings; retain scanner limitations and confidence.
- [ ] Provide incremental result comparison, safe rerun of a recorded assessment and exportable diagnostics.
- [ ] Evaluate integrations with approved external scanners through adapter contracts; preserve source attribution and authorization boundaries.

### ASSET — Inventory & reconnaissance [P1/P2]

- [ ] Normalize domains, subdomains, IP addresses, services, URLs, APIs, repositories and technology observations as typed assets.
- [ ] Import owned inventory from CSV, JSON, DNS records, OpenAPI, GraphQL schemas and authorized scanner outputs.
- [ ] Integrate permitted passive data providers with credential isolation, attribution and quotas.
- [ ] Record asset provenance, first/last observed timestamps, confidence and ownership verification status.
- [ ] Keep discovery separate from testing permission; support manual review of newly discovered assets.
- [ ] Track historical asset changes, DNS changes, service changes and approved technology observations.
- [ ] Provide asset search, deduplication, tags, custom fields and scoped inventory exports.
- [ ] Link assets to findings, HTTP evidence, scans, notes and bounty scope records.

### GRAPH — Attack surface visualization [P2]

- [ ] Provide interactive relationship graphs with domain, host, service, endpoint and finding nodes.
- [ ] Show typed edges, provenance, confidence, timestamps and relationship direction.
- [ ] Add pan/zoom, layout selection, grouping, filtering and graph search.
- [ ] Expand from existing authorized research data; never start active testing merely by expanding a node.
- [ ] Support saved graph views and exportable investigation snapshots.
- [ ] Add large-graph virtualization or clustering and reproducible layout tests.

### MONITOR — Continuous authorized monitoring [P2]

- [ ] Schedule passive inventory refreshes and separately authorized periodic assessments.
- [ ] Notify about meaningful changes, newly observed assets, scope changes and confirmed regressions.
- [ ] Deduplicate recurring observations; support notification throttling and maintenance windows.
- [ ] Revalidate authorization and program policy before each scheduled execution.
- [ ] Provide job history, change summaries and user-configurable retention.

**Exit gate:** Publish a repeatable benchmark in controlled test environments. Report results honestly rather than claiming feature or quality parity with Burp based on checklist completion.

---

## M4 — Bug bounty program integrations

> Integrate official researcher-facing APIs first. Program listings are not blanket permission to test. Respect each platform's terms, account access, engagement rules and automated testing restrictions.

### BOUNTY — Provider-agnostic integration layer [P1]

- [ ] Define a `BountyProvider` adapter with capability discovery, account connection, program listing, program details, scope retrieval and report synchronization.
- [ ] Maintain a normalized `Program`, `ScopeEntry`, `ScopeSnapshot`, `ProgramPolicy`, `ExternalReport`, `ReportDraft`, `SyncRun` and `ProviderAccount` model.
- [ ] Preserve original provider identifiers, source links, raw policy snapshots, fetch timestamps and provider-specific metadata.
- [ ] Distinguish public, private, invited, unavailable and closed engagements when the provider exposes them.
- [ ] Distinguish in-scope assets, exclusions, bounty eligibility, excluded weaknesses and specific restrictions; do not merge them into a single boolean.
- [ ] Implement credential connection checks, least-privilege tokens, secret storage, revocation and account switching.
- [ ] Handle pagination, rate limits, retry/backoff, API version changes, access errors and partial sync failures.
- [ ] Implement read-only initial synchronization, on-demand refresh and optional scheduled refresh.
- [ ] Show scope diffs with additions, removals, changed restrictions and effective timestamps.
- [ ] Require manual review before adopting widened permissions; suspend affected jobs when authorization is withdrawn or stale.
- [ ] Keep separate snapshots for each account and program; never publish or cross-share private engagement information.
- [ ] Provide manual import and source-link fallback for fields or actions not available via official APIs.
- [ ] Build a searchable Programs directory: provider, status, asset type, eligibility, scope change and saved program filters.
- [ ] Create a local Vault from a selected program with explicit confirmation, scope snapshot and authorization review.
- [ ] Offer watchlists, scope-change inbox, research notes and saved program views.

### H1 — HackerOne integration [P1]

Official researcher API: <https://api.hackerone.com/getting-started-hacker-api/> and <https://api.hackerone.com/hacker-resources/>.

- [ ] Connect a researcher account using supported Hacker API credentials.
- [ ] Import accessible programs and program details from the Hacker API.
- [ ] Import structured scopes, excluded weakness/reward categories and supported weakness metadata.
- [ ] Preserve platform scope identifiers, eligibility and source program references.
- [ ] Synchronize the researcher's reports and report details where accessible.
- [ ] Link a local finding to its external report ID and platform state; preserve unknown states without lossy mapping.
- [ ] Provide local report preparation and a preview with scope, evidence, impact and redaction checks.
- [ ] Evaluate documented report intents and attachment operations; expose only supported actions for the current credentials.
- [ ] Keep final report submission a deliberate, separately confirmed human action. Never submit automatically from a scan or agent.
- [ ] Optional: import accessible Hacktivity metadata and personal earnings/payout history; enforce disclosure and access restrictions.
- [ ] Add fixture-based contract tests and a documented opt-in real-account smoke test that avoids creating external reports.

### BC — Bugcrowd integration [P1]

Official researcher API: <https://docs.bugcrowd.com/hacker-api/getting-started/> and <https://docs.bugcrowd.com/hacker-api/latest/>.

- [ ] Connect a Hacker API-enabled, identity-verified researcher account; show unavailable access states clearly.
- [ ] Discover accessible engagements and retrieve engagement details and scope.
- [ ] Normalize target categories and exclusions without treating missing information as permission.
- [ ] Synchronize available submissions, details and activity history.
- [ ] Use `read:engagement_list` and `read:submissions` as applicable; avoid requesting unnecessary privileges.
- [ ] Enable remote draft creation only if `write:draft_submissions` is available and explicitly granted; Bugcrowd Researcher Success must enable write access for eligible accounts.
- [ ] Treat remote drafts as drafts, not submitted reports. Keep final submission in the authorized platform workflow; provide a deep link/manual handoff.
- [ ] Handle identity verification, disabled API, expired/revoked credentials and insufficient-scope responses distinctly.
- [ ] Provide fixture-based contract tests for scope changes, pagination, errors and draft capability gating.

### PROVIDERS — Additional platforms [P2]

- [ ] Evaluate Intigriti, YesWeHack, and other relevant platforms independently for documented researcher API access, terms and field coverage.
- [ ] Implement adapters only for permitted capabilities; do not substitute undocumented private endpoints or bypass access restrictions.
- [ ] Support custom/private engagements with manual authorization records and scope files.
- [ ] Support provider-specific report templates, status mappings and source links.

### BOUNTY-UX — Researcher cockpit [P2]

- [ ] Program dashboard: current engagement rules, scope version, research progress and latest changes.
- [ ] Cross-program research overview with last activity, findings by status and personal notes.
- [ ] Personal bounty analytics using actual authorized account data: report outcomes, duplicates, accepted findings and recorded rewards.
- [ ] Keep estimated reward ranges distinct from confirmed amounts and avoid promising rewards for findings.
- [ ] Display report readiness, missing evidence and external submission state; never imply a draft has been accepted.

**Exit gate:** Both primary providers pass mocked contract tests, account capability checks and authorized read-only smoke tests where access is available. Scope removal blocks affected operations, private records remain isolated, and no external report can be sent unintentionally.

---
## M5 — Findings, evidence, research notebook & reports

### FIND — Vulnerability management [P1]

- [ ] Normalize finding titles, affected assets, severity, confidence, source, weakness taxonomy and lifecycle state.
- [ ] Support CVSS v3.1/v4.0 scoring with explicit vectors and user overrides; store version and provenance.
- [ ] Enrich applicable CVEs with published CVSS, EPSS and CISA KEV metadata; never apply CVE-specific scores to unrelated findings.
- [ ] Add deterministic duplicate detection and human-reviewed merge/split operations.
- [ ] Distinguish suspected, validated, false positive, duplicate, reported, accepted, resolved and reopened findings.
- [ ] Support retesting, remediation notes, change history and evidence-based severity rationale.
- [ ] Provide filtering, bulk classification, assignment, tags and status summaries.
- [ ] Link every finding to source evidence, assets, scan run and relevant scope snapshot.
- [ ] Support import/export of common vulnerability formats via explicitly documented mappings (e.g., SARIF, JSON and CSV).

### EVIDENCE — Research evidence store [P1]

- [ ] Attach HTTP messages, screenshots, logs, files, notes and scanner results to findings.
- [ ] Record provenance, capture timestamp, checksum, actor and relevant application version.
- [ ] Maintain immutable originals and separately edited/redacted copies.
- [ ] Add evidence previews, annotation, captions, references and safe export bundles.
- [ ] Detect sensitive information before exporting and require review of redaction results.
- [ ] Support per-engagement retention, access permissions and secure deletion policies.

### NOTES — Research notebook [P1/P2]

- [ ] Markdown or structured rich-text editor with local autosave, search and revisions.
- [ ] Organize pages, folders, tags, backlinks and research templates by vault.
- [ ] Embed references to findings, HTTP captures, assets, scans and evidence without duplicating data.
- [ ] Provide checklists, hypotheses, investigation journals and research timelines.
- [ ] Add graph links between related notes and technical entities.
- [ ] Export selected notes to portable Markdown without leaking private references or credentials.

### REPORT — Report Studio [P1/P2]

- [ ] Structured report editor: summary, scope, methodology, findings, evidence, impact, limitations and remediation.
- [ ] Provide bug bounty and professional pentest report templates with editable organization branding.
- [ ] Generate reports from explicitly selected findings and evidence; preserve source links and provenance.
- [ ] Export Markdown, HTML and PDF; evaluate DOCX where demanded by customers.
- [ ] Provide executive and technical views, severity tables, appendix and retest summary.
- [ ] Validate required sections, broken references, redaction and version metadata before export.
- [ ] Support report snapshots, revisions, reviewer comments and approval history.
- [ ] Keep external submission separate from report generation and require final human review.

**Exit gate:** A researcher can complete an authorized engagement, organize evidence, review findings, and export a consistent, redacted report without leaving Phantom.

---

## M6 — Workflow automation, extensibility & integration contracts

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

- [ ] Maintain a machine-readable capability manifest and feature parity matrix for GUI, CLI, REST and MCP.
- [ ] Expose typed research resources: authorized vault metadata, scope snapshots, asset inventory, findings, evidence references, job status and report drafts.
- [x] Provide bounded operations through the same application services; separate read-only capabilities from operations with side effects (tool hints). Permission checks per actor remain open.
- [ ] Return structured results, stable references, pagination and explicit unsupported/denied states.
- [ ] Support actor identity, least-privilege tool grants, per-engagement permissions and revocation.
- [ ] Require explicit human approvals for sensitive active testing and external submissions; do not grant agents unrestricted proxy, credential or network access.
- [ ] Protect against prompt injection in captured messages, websites, reports and imported content by treating them as untrusted data.
- [ ] Redact secrets from model-facing tool outputs; expose only necessary evidence and metadata.
- [ ] Add interface contract and authorization parity tests; permissions may intentionally differ between human and agent interfaces.
- [x] Document MCP setup, transport, capability discovery, configuration and errors (docs/mcp.md).

**Exit gate:** The same supported read operation returns consistent canonical state across clients. Policy denials cannot be bypassed by switching interfaces. Plugins and workflows cannot silently gain new capabilities.

---

## M7 — Phantom Agent: AI-assisted security research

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

---

## M8 — Enterprise research capabilities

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
- [ ] Append-only or tamper-evident audit logs with export, search and actor attribution.
- [ ] Finding ownership, remediation SLA, exceptions, risk acceptance and approval workflows.
- [ ] Executive reporting: trends, remediation progress, coverage, scope and risk summaries.
- [ ] Compliance-oriented report mappings for OWASP, PCI DSS and other relevant frameworks; do not claim certification or compliance from mappings alone.
- [ ] Data residency, retention, encryption and access logging requirements.
- [ ] Incident handling, access revocation, backup verification and disaster recovery exercises.

### DEPLOY — Deployment options [P3]

- [ ] Document local, self-hosted and optional managed deployment models.
- [ ] Support approved private execution environments with scoped identities and restrictive network policies.
- [ ] Implement job ownership, resource quotas, fair scheduling and observable resource consumption.
- [ ] Require tenant and network isolation before any multi-tenant execution is exposed publicly.
- [ ] Provide health checks, metrics, tracing, upgrade/rollback paths and backup/restore instructions.
- [ ] Evaluate private storage and regional deployment only against customer requirements.

### CONNECT — Business & engineering integrations [P2/P3]

- [ ] GitHub / GitLab: link findings to authorized repositories and synchronize explicitly selected issues.
- [ ] Jira / Linear: create or update remediation tickets after user review.
- [ ] Slack / Microsoft Teams / email: scoped notifications with redacted payloads.
- [ ] CI/CD: ingest approved security results and report regression status through documented interfaces.
- [ ] SIEM / vulnerability management: structured, authenticated export and ingestion adapters.
- [ ] Webhooks: signature verification, replay protection, retries, event filtering and delivery logs.
- [ ] Optional standards-based integrations for approved external evidence, asset inventories and compliance workflows.

**Exit gate:** Independent security review of tenant isolation, access control, secrets, audit and disaster recovery. No shared hosted release before isolation and abuse-prevention controls are verified.

---

## M9 — Distribution, community & optional commercial services

### RELEASE — Developer and researcher experience [P1/P2]

- [ ] Reproducible setup and upgrades on supported operating systems.
- [ ] Package dependencies with pinned, documented versions; evaluate desktop packaging after core service contracts stabilize.
- [ ] Provide first-run setup, sample lab workspace and contextual onboarding.
- [ ] Publish user guides for Proxy, Scanner, Vaults, Programs, Reports, MCP and supported integrations.
- [ ] Add migration guides, changelogs, release notes, compatibility matrix and known limitations.
- [ ] Establish contribution guidelines, issue templates, code style and test requirements.
- [ ] Provide signed release artifacts where feasible and a security update process.
- [ ] Document support channels and optional privacy-respecting, opt-in diagnostics.

### HOSTED — Optional paid services [P3]

- [ ] Validate demand with design partners before introducing recurring infrastructure costs.
- [ ] Evaluate paid collaboration, secure synchronization, managed research data storage and bounded AI assistance as independent value propositions.
- [ ] Measure real cost per user and task, storage, provider usage and support burden.
- [ ] Provide metering, explicit quotas, usage visibility and cancellation controls before any paid beta.
- [ ] Document data handling, retention, acceptable use, support and refund policies.
- [ ] Keep the existing MIT-licensed core available; separately review licensing for new components and dependencies.
- [ ] Introduce subscriptions only after usage economics, reliability and security requirements have been validated.

---

## 3. Feature parity matrix (maintain in the repository)

Example initial state; update against the current working tree. `Verify` means no claim of current completion. `N/A` may be appropriate for a particular interface, with a documented rationale.

| Capability | GUI | CLI | REST | MCP | Tests | Policy |
|---|---|---|---|---|---|---|
| Vault list / details | Verify | Verify | Verify | Verify | Verify | Required |
| Scope and policy review | Verify | Verify | Verify | Verify | Verify | Required |
| Proxy lifecycle and settings | Verify | Verify | Verify | Limited/verify | Verify | Required |
| Capture inspection | Verify | Verify | Verify | Restricted/verify | Verify | Required |
| Manual request workspace | Verify | Verify | Verify | Restricted/verify | Verify | Required |
| Signature validation | Verify | Verify | Verify | Verify | Verify | Required |
| Scan job lifecycle | Verify | Verify | Verify | Restricted/verify | Verify | Required |
| Asset inventory | Verify | Verify | Verify | Verify | Verify | Required |
| Findings and evidence | Verify | Verify | Verify | Verify | Verify | Required |
| Bounty program read sync | Planned | Planned | Planned | Planned | Planned | Required |
| Report drafting | Planned | Planned | Planned | Planned | Planned | Required |
| External report submission | Planned | Optional | Planned | Human handoff | Planned | Explicit approval |

Parity means coherent data, behavior and contracts for permitted operations, not identical unrestricted access from every interface.

## 4. Definition of done — every page, component and capability

- [ ] Real service implementation; mock data restricted to tests, fixtures and clearly labeled demos.
- [ ] Consistent domain model, typed input validation, persisted state and migration coverage where applicable.
- [ ] Appropriate authorization and policy checks for every entry point.
- [ ] GUI accessibility, responsive layout, keyboard interaction and visual consistency.
- [ ] Honest loading, success, error, empty, cancellation and unsupported states.
- [ ] GUI/CLI/REST/MCP capability matrix updated with rationale for restrictions or unavailable features.
- [ ] Unit, integration, contract and end-to-end tests as appropriate.
- [ ] Negative tests for scope denial, revoked permissions, cross-vault access and malformed data.
- [ ] Security review for credential handling, data exports, untrusted content and resource consumption.
- [ ] Performance checks for realistic data volumes and documented resource limits.
- [ ] User documentation, release notes and upgrade behavior updated.
- [ ] Browser/screenshot review for visual features; backend tests for behavioral claims.

## 5. Quality benchmarks & public release gates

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

## 6. References & integration constraints

Official documentation reviewed on 2026-11-27:

- [HackerOne Hacker API — getting started](https://api.hackerone.com/getting-started-hacker-api/)
- [HackerOne Hacker API — resources](https://api.hackerone.com/hacker-resources/) — programs, structured scopes, scope exclusions, weaknesses, reports and report-intent capabilities.
- [HackerOne Hacker API — reference](https://api.hackerone.com/hacker-reference/)
- [Bugcrowd Hacker API — getting started](https://docs.bugcrowd.com/hacker-api/getting-started/) — researcher eligibility, engagement scope, submissions and drafts.
- [Bugcrowd Hacker API — authentication and scopes](https://docs.bugcrowd.com/hacker-api/authentication/) — API access, verified identity and separately enabled draft-write permission.
- [Bugcrowd Hacker API — reference](https://docs.bugcrowd.com/hacker-api/latest/)
- [PortSwigger desktop tools](https://portswigger.net/burp/documentation/desktop/tools) — feature benchmark, not a mandate to clone Burp.
- [PortSwigger session settings](https://portswigger.net/burp/documentation/desktop/settings/sessions)
- [PortSwigger extension capabilities](https://portswigger.net/burp/documentation/desktop/extend-burp)
- [Phantom Framework repository](https://github.com/Kuduxaaa/phantom-framework)

Provider access, schemas, platform terms and engagement policies may change. Recheck them before implementing each integration; documentation alone does not establish that a particular researcher account is eligible. No live platform credentials were used to validate the integrations in this roadmap.

---

## Available

### Engines and tooling
- **Signature engine**: YAML templates, parser, validator, DSL, matchers
  (word, regex, status, size, binary, dsl), extractors, multi-step requests,
  batteringram / pitchfork / clusterbomb payload modes.
- **26 built-in templates**: SQLi, XSS, SSTI, XXE, LFI, SSRF, CRLF, RCE,
  403 bypass, open redirect, host header injection, exposures.
- **Crawler**: same-origin link, parameter and form discovery.
- **ph-proxy**: forward proxy with MITM TLS (auto-generated CA), WebSocket
  tunnelling.
- **CLI** (`ph scan`, `ph template list|validate|info`, `ph proxy`).
- **MCP server** inside the backend with the same tools as the interface (vaults, targets, findings, scans, signatures, proxy, history, replay, intercept).

### Workstation (foundation milestone)
- REST API and WebSocket realtime channel.
- Vaults as system context, with scope enforced on the backend.
- Targets, findings with triage status, scans with a real lifecycle.
- Signatures stored server-side, validated by the backend parser.
- Proxy capture inside the app with live HTTP history and replay.
- Intercept (API and realtime events): hold requests and/or responses,
  edit the start line, headers and body, then forward or drop them. The
  switch is separate from starting the proxy, can be limited to in-scope
  hosts, and held messages are forwarded unchanged after a timeout
  (5 minutes by default). History marks intercepted and edited flows and
  stores what was actually sent. See `docs/proxy-protocols.md`.
- Docker Compose deployment, loopback-only by default.

---

## Known limitations

Found in review and not fixed yet:

- [ ] Scope patterns use shell wildcards; `*example.com` also matches
      `evilexample.com`. Validate patterns on save (only `*.` prefixes).
- [ ] Scope is checked by host name, not by resolved IP; an in-scope name
      that resolves to 127.0.0.1 or 169.254.169.254 is still reachable.
      Planned as an opt-in guard for scans and replay.
- [ ] IPv6 loopback (`[::1]`) is rejected by the trusted-host check.
- [ ] HTTP history keeps at most 5000 rows in memory; older pages load on scroll.
- [ ] A request's in-scope flag is set at capture time; changing the vault
      scope does not re-flag history that is already stored.
- [ ] HTTP/2 and HTTP/3 are not intercepted; see `docs/proxy-protocols.md`.
- [ ] The backend has no authentication (local, single-user, loopback only).
- [ ] Docker images and the PostgreSQL path are not yet covered by CI.

---

## Planned

### Proxy
- [ ] Intercept filter rules (host, method, path) beyond the in-scope switch
- [ ] Match & replace rules
- [ ] Query language for HTTP history filtering
- [ ] Saved filters, bookmarks and request tags (stored on the backend)
- [ ] Comparer: diff two requests or responses in the shared message viewer
- [ ] Automate / intruder-style fuzzing from a captured request
- [ ] HAR import and export, with optional redaction of cookies, tokens and
      credentials
- [ ] WebSocket message history (frames are relayed today, not recorded)
- [ ] Capture size limits, retention policy and storage quota as settings
- [ ] CA management: regenerate the CA, show its fingerprint and expiry
- [ ] HTTP/2 interception; HTTP/3 (QUIC) evaluation
- [ ] Upstream proxy and SOCKS support

### Scanning
- [ ] Pause and resume (needs checkpointing in the signature engine)
- [ ] Scheduled and recurring scans
- [ ] Remote scan workers (queue-backed executor)
- [ ] Out-of-band interaction server for blind SSRF / XXE / RCE
- [ ] Authenticated scanning (session handling, macros)

### Reconnaissance modules
Listed in the original README but not implemented yet:
- [ ] Subdomain enumeration (passive + active)
- [ ] DNS resolution and record enumeration
- [ ] Port scanning and service detection
- [ ] Technology fingerprinting
- [ ] JavaScript analysis (endpoints, secrets)
- [ ] API discovery (REST, GraphQL, WebSocket)
- [ ] Asset inventory and change tracking

### Research workflow
- [ ] Notes (per vault and per target, markdown)
- [ ] Workflows: chain engines and modules into reusable pipelines
- [ ] Reporting: export findings to Markdown / PDF / platform formats
- [ ] Bug bounty platform integration (scope import, report submission)
- [ ] Settings screen for scanner defaults and the rest of the app (proxy
      listener settings are available under Proxy → Settings)

### Platform
- [ ] Authentication and user accounts
- [ ] Multi-user workspaces and roles
- [ ] Plugin system for third-party engines and UI panels
- [ ] Encrypted secrets storage
- [ ] Licensing and editions
- [ ] Desktop packaging

**Build for researchers. Ship complete workflows. Keep the core open.**

⛩️ **PHANTOM** — *In umbris vigemus.*

