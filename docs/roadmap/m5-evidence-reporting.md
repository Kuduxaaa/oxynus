# M5 — Findings, evidence, research notebook & reports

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
