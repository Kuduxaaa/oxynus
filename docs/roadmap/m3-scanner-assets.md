# M3 — Scanner quality, reconnaissance & asset intelligence

### SCAN — Existing scanner evolution [P1]

- [x] Preserve the existing DSL, crawler, signature engine, matcher and extractor implementations. — The engines are kept and guarded by tests: matchers (status, word, regex, negative, DSL) and extractors (JSON, regex, header) against the scan lab, every built-in signature compiled and run against it, the crawler in scan runs (`test_scan_benchmark.py`, `test_signature_fields.py`, `test_scan_history.py`).
- [x] Inventory supported template fields, matcher types, extractors, execution semantics and limits. — `docs/reference/signatures/` (requests, matchers, extractors, variables, attacks, examples, how a scan runs signatures) with a Supported fields table matching the lists the compiler enforces (`app/core/signatures/fields.py`).
- [x] Document exactly which signature syntax the engine supports; reject unsupported fields clearly. — Every key outside the supported lists is refused when a signature is saved, with where it is and, for keys known from other engines, why; request-level `redirects` and `max-redirects` are honoured instead of ignored; every built-in signature passes, and one that used an ignored `metadata` block now uses `info` (`test_signature_fields.py`).
- [ ] Provide template schema validation, versioning, author metadata, tags and provenance.
- [ ] Implement real scan configuration, scheduling options, resource budgets, progress, cancellation and result persistence.
- [ ] Add signed or trusted template repository support with pinned versions and change review; never execute arbitrary imported code by default.
- [x] Create deterministic test fixtures and lab benchmarks for detection coverage, false positives, false negatives, resource use and regression behavior. — A deterministic lab in hardened and vulnerable modes: zero false positives across all built-in signatures, the known weaknesses found (XSS three ways, error-based SQL injection, SSRF), a request budget, run on every CI build; it found and led to fixing four false-positive signatures (`tests/scan_lab.py`, `test_scan_benchmark.py`).
- [ ] Add controlled authenticated and browser-aware crawling tests; verify SPA discovery and API metadata ingestion in owned labs.
- [x] Distinguish observed evidence, suspected findings and validated findings; retain scanner limitations and confidence. — Observations stay in history and the asset inventory, findings move from `suspected` through `validated`, each has a confidence, and a signature's `info.confidence` and `info.limitations` reach the findings it produces (built-ins say what they cannot tell, shown in the Evidence tab) (`test_signature_confidence.py`, `test_finding_normalization.py`).
- [ ] Provide incremental result comparison, safe rerun of a recorded assessment and exportable diagnostics.
- [ ] Evaluate integrations with approved external scanners through adapter contracts; preserve source attribution and authorization boundaries.

### ASSET — Inventory & reconnaissance [P1/P2]

- [x] Normalize domains, subdomains, IP addresses, services, URLs, APIs, repositories and technology observations as typed assets. — *Progress (backend, `c58c34e`):* 13 typed assets per vault (`research_assets`, migration `b7e5c3a9d2f8`) with canonical keys: lower-case IDNA hosts, compressed IPv6, `host:port/protocol` services, `METHOD scheme://host:port/{id}` endpoint templates, APIs, header-fingerprinted technologies, certificates, e-mail, repositories (`docs/guides/assets.md`, `test_assets_keys.py`, `test_assets_fingerprints.py`). Interface: the Assets page lists them by type with filters and counts (`views/AssetsView.vue`, `docs/guides/assets.md`).
- [ ] Import owned inventory from CSV, JSON, DNS records, OpenAPI, GraphQL schemas and authorized scanner outputs. — *Progress (backend, `c58c34e`):* CSV / JSON inventories and OpenAPI 3 / Swagger 2 (JSON, YAML with aliases refused) with dry run, per-row errors, size and row limits, content-addressed idempotent apply; targets, scans and findings ingested by sync (`test_assets_imports.py`); Import panel with preview on the Assets page. DNS records and GraphQL schemas open.
- [ ] Integrate permitted passive data providers with credential isolation, attribution and quotas.
- [ ] Record asset provenance, first/last observed timestamps, confidence and ownership verification status. — *Progress (backend, `c58c34e`):* observations per source record (proxy_flow, scan, crawler, signature, finding, target, import, manual, agent) with confidence, first / last seen, counts and aggregated confidence; ownership verification open.
- [x] Keep discovery separate from testing permission; support manual review of newly discovered assets. — *Progress (backend, `c58c34e`):* review `discovered` / `accepted` / `ignored` (user-only, bulk), scope state computed from the vault scope and recomputed on scope change; agents only propose (`test_assets_api.py`, `test_mcp_assets.py`). Interface: the Assets page opens on the discovered queue, with accept and ignore per row, per selection and in the inspector; scope is shown, never set there.
- [ ] Track historical asset changes, DNS changes, service changes and approved technology observations. — *Progress (backend, `c58c34e`):* bounded history (created, observed, changed with technology versions per host, reviewed, scoped, edited, removed, restored); DNS history open (no DNS source yet).
- [x] Provide asset search, deduplication, tags, custom fields and scoped inventory exports. — *Progress (backend, `c58c34e`):* filters (type, review, scope, tag, source, search, seen since, findings, host) with keyset paging, dedup per (vault, type, key), tags / notes / bookmarks via annotations (kind `asset`), custom fields, JSON / CSV export under the export redaction policy (`test_assets_export.py`). Interface: search, bookmark, tags, note and custom fields in the inspector, and Export of the filtered inventory (`assetExport.spec.ts`).
- [ ] Link assets to findings, HTTP evidence, scans, notes and bounty scope records. — *Progress (backend, `c58c34e`):* `affected_by` findings, `belongs_to` targets, flow and scan observations, `[[asset:id]]` note references and backlink counts (`test_assets_isolation.py`); bounty scope records open.

### GRAPH — Attack surface visualization [P2]

- [x] Provide interactive relationship graphs with domain, host, service, endpoint and finding nodes. — *Progress (backend, `c58c34e`):* graph endpoint and `asset_graph`: focus walk (depth ≤ 3) or filtered view, finding and target nodes, level and group hints (`test_assets_graph.py`). Interface open. Interface: the Assets page Graph view draws them on a force layout with findings and targets optional (`components/assets/PAssetGraph.vue`, `assetGraph.spec.ts`).
- [x] Show typed edges, provenance, confidence, timestamps and relationship direction. — *Progress (backend, `c58c34e`):* edges carry relation, direction, origin, per-source counts, confidence, first / last seen and details. Interface: hovering a node lists its relations with direction, peer, confidence, the sources that saw them and when last, strongest first (`edgesOf`, `assetGraph.spec.ts`).
- [x] Add pan/zoom, layout selection, grouping, filtering and graph search. — Pan, zoom and fit; Force, By domain (clustered by registrable domain) and Rings (by distance from a focused asset) layouts; the page filters plus findings and targets toggles; highlight search (`useForceGraph.ts`, `assetGraph.spec.ts`).
- [x] Expand from existing authorized research data; never start active testing merely by expanding a node. — *Progress (backend, `c58c34e`):* graph reads stored relations only; a test asserts no outbound connection. Interface: Shift+click focuses the graph on an asset with depth 1 to 3, reading stored relations only.
- [ ] Support saved graph views and exportable investigation snapshots.
- [ ] Add large-graph virtualization or clustering and reproducible layout tests. — *Progress (backend, `c58c34e`):* server bounds (500 nodes, 2,000 edges, `truncated`) and `groups` cluster hints; virtualization and layout open.

### MONITOR — Continuous authorized monitoring [P2]

- [ ] Schedule passive inventory refreshes and separately authorized periodic assessments.
- [ ] Notify about meaningful changes, newly observed assets, scope changes and confirmed regressions.
- [ ] Deduplicate recurring observations; support notification throttling and maintenance windows.
- [ ] Revalidate authorization and program policy before each scheduled execution.
- [ ] Provide job history, change summaries and user-configurable retention.

**Exit gate:** Publish a repeatable benchmark in controlled test environments. Report results honestly rather than claiming quality based on checklist completion.
