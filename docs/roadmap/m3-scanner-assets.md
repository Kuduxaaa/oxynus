# M3 — Scanner quality, reconnaissance & asset intelligence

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
