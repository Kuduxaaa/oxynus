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

- [x] Markdown or structured rich-text editor with local autosave, search and revisions. — *Progress (backend, `a3b2ba0`):* Markdown notes per vault (1 MiB, exact bodies), autosave-friendly revisions coalesced per writer within 60 s (200 / 32 MiB kept, restore as a new revision), ranked case-insensitive search with keyset pages; migration `d5a9c3e7f1b4` (`docs/notes.md`, `test_notes_api.py`, `test_notes_revisions.py`, `test_notes_search.py`). Editor interface not built. Interface (uncommitted): Notes page with an autosaving Markdown writer, write / split / read views, backend search, revision history with a line diff and restore.
- [x] Organize pages, folders, tags, backlinks and research templates by vault. — *Progress (backend, `a3b2ba0`):* folder tree (8 levels, delete keeps notes), vault research tags on notes (`note_tags`), pins, archive, backlinks per object and per note, built-in journal / hypothesis / checklist / timeline / finding templates (`test_notes_folders.py`, `test_notes_links.py`, `test_notes_isolation.py`). Interface not built. Interface (uncommitted): sidebar folder tree (create, rename, delete in place, drag notes and folders), tag chips and picker, template gallery.
- [x] Embed references to findings, HTTP captures, assets, scans and evidence without duplicating data. — *Progress (backend, `a3b2ba0`):* `[[kind:id]]` / `[[kind:id|text]]` for flows, targets, findings, scans, assets, notes, payload collections, attacks and Repeater tabs; only kind and id are stored, labels resolved on read, deleted objects read `exists: false` and never break the note (`test_notes_links.py`). Evidence references wait for the evidence store. Interface (uncommitted): `[[` autocomplete over requests, findings, targets, notes, scans, payload collections, attacks and Repeater tabs; reference chips open the object and show missing ones; backlinks on target, finding and request panels with "New note about this".
- [x] Provide checklists, hypotheses, investigation journals and research timelines. — *Progress (backend, `a3b2ba0`):* templates for each, Markdown task counts on every note, MCP `append` for agents' journals (`test_notes_api.py`, `test_mcp_notes.py`). A timeline view is not built. Interface (uncommitted): templates in the gallery and the new-note menu, tasks ticked in the reading view.
- [ ] Add graph links between related notes and technical entities. — *Progress (backend, `a3b2ba0`):* `GET /notes/graph` and MCP `note_graph`: every note, each referenced object (missing ones flagged) and one edge per reference (`test_notes_links.py`). Graph view not built. Interface (uncommitted): backlinks and outgoing links in the note side panel; graph view still to build.
- [x] Export selected notes to portable Markdown without leaking private references or credentials. — *Progress (backend, `a3b2ba0`):* one note as Markdown with front matter, chosen ids, a folder or the vault as a ZIP; portable mode turns references into plain text and drops every id; export redaction policy (redact / reveal / ask) applies (`test_notes_export.py`). Export menu not built. Interface (uncommitted): export of one note or all notes from the side panel under the export policy, probed first.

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
