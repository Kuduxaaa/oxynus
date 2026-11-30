# M0 — Core integrity, architecture & UX foundation

### CORE — Shared application services [P0]

- [ ] Inventory the current GUI, REST and MCP features; reconcile mock versus implemented behavior.
- [ ] Extract or consolidate shared domain services for vaults, assets, captures, scans, templates, findings and settings.
- [ ] Version public API contracts and use generated or validated frontend types.
- [ ] Define stable resource identifiers, pagination, filtering, sorting and structured errors.
- [ ] Implement explicit long-running job states: queued, running, paused where supported, cancelled, failed and completed.
- [ ] Add cancellation, timeout, retry, idempotency and restart recovery semantics.
- [x] Stream real events and progress with reconnect/resume support; never simulate production activity. — realtime channel with reconnect, resync and stale-socket guards (`92f8f7b`, `fb462bc`); stores keep data across reconnects (`5a51ca1`).
- [x] Provide consistent service health, capability discovery and diagnostic information. — `/system/health` (liveness), `/system/info` and MCP `system_info` (version, engines, proxy), the generated GUI/REST/MCP parity matrix as capability discovery, and Diagnostics (Phase H): `/system/diagnostics` reads the database and its migration against the code's head, file storage writability, disk space, scan workers, background tasks and the proxy, user only, shown in Settings → Diagnostics with Copy report (`tests/test_diagnostics.py`, `docs/reference/diagnostics.md`).
- [x] Introduce database migrations, transactional writes and backward-compatible project upgrades. — Alembic migrations applied by `run.py` (`92f8f7b`, `f768853`); services own the commit.
- [ ] Store binary artifacts separately from metadata; provide integrity checks and bounded storage. — *Progress:* vault files are content-addressed on disk apart from their rows, with SHA-256 verification on read and on request, per-file and per-vault quotas and revision bounds (`1df0fe3`, `tests/test_files_*.py`); captured request and response bodies still live in the database.
- [ ] Define retention, deletion, archival, backup and restore policies.
- [x] Add per-vault isolation and prohibit accidental cross-vault data access. — every service resolves objects through the vault of the route; isolation suites per module (`test_annotation_isolation.py`, `test_assets_isolation.py`, `test_comparisons_isolation.py`, `test_files_isolation.py`, `test_intruder_isolation.py`, `test_notes_isolation.py`, `test_payload_isolation.py`, `test_repeater_isolation.py`, `test_reports_isolation.py`); tokens are bound to vaults at the MCP boundary; the Phase H security review closed the remaining path, agent requests to the workstation's own API.

### POLICY — Authorization & research scope [P0]

- [ ] Separate asset discovery, explicit testing authorization, scope membership and bounty eligibility in the data model.
- [ ] Support typed scope entries: host/domain, URL/path, IP/CIDR, application identifiers and other platform-specific asset types.
- [ ] Preserve exact provider rules, exceptions, restrictions, effective dates and provenance.
- [ ] Normalize domains, internationalized names, IPs, ports and URLs without silently widening scope.
- [x] Apply explicit exclusions before allowances and reject ambiguous authorization. — `ScopePolicy`: out rules win (`92f8f7b`, `tests/test_scope.py`).
- [ ] Re-evaluate authorization on destination changes, redirects and newly resolved endpoints. — *Progress:* every redirect hop is re-checked for engine traffic (`92f8f7b`, `tests/test_engines.py`); resolved-IP checks are open (see Known limitations).
- [ ] Define permitted operations, test windows, request budgets and engagement-specific rules.
- [x] Enforce controls at the backend execution boundary for every relevant interface, not only in the frontend. — REST and MCP call the same services and scope checks (`92f8f7b`, `7fafb8f`, `tests/test_mcp.py`).
- [ ] Prevent automatic expansion of active testing permission from discovered assets or imported traffic.
- [ ] Treat provider scope changes, stale rules and expired authorization as explicit events requiring revalidation.
- [ ] Provide an immutable-enough audit trail of authorization decisions, actor, policy version and outcome.
- [ ] Add an emergency stop, revocation propagation and safe cancellation for running jobs.
- [ ] Ensure capture, read-only inspection and active testing are distinct permissions.

### SECURITY — Product hardening [P0]

- [ ] Default local services to loopback, authenticate any intentionally exposed control plane and prevent open-proxy operation.
- [x] Verify upstream TLS by default; surface exceptions clearly and restrict them to deliberate, authorized configuration. — one policy (`app/core/tls/`) for proxy, replay and scans: system CA store, `insecure_hosts` (exact or `*.` suffix), `allow_insecure`, `ca_bundle`, saved under `proxy.tls` (`GET`/`PUT /api/v1/proxy/tls`); failures give a 502 with the fix and are recorded on the flow or scan (`b8933c2`, UI `18111f1`, `tests/test_upstream_tls.py`, `tests/test_upstream_tls_scan.py`, `tests/test_tls_policy.py`).
- [x] Protect CA private keys with restrictive permissions; export only public CA certificates. — `ca-key.pem` written atomically with 0600 in a 0700 directory, older files tightened on load, only `ca.pem` served; Windows relies on the profile ACL, no encryption at rest (`b8933c2`, `tests/test_proxy_certs.py`).
- [ ] Store API tokens and credentials in an OS keychain or encrypted secret store; use secret references in records.
- [ ] Mask credentials, cookies, authorization headers and sensitive fields in views, logs, previews and exports. — *Progress:* shared frontend redaction service across all views, scan logs, previews and copy/cURL exports (`74d4400`, `src/utils/__tests__/secrets.spec.ts`); MCP output and server-side export policies are open.
- [x] Require explicit reveal and distinguish display masking from data encryption and actual deletion. — per-view reveal; editors read-only while secrets are hidden; captured bytes never changed (`74d4400`).
- [x] Isolate untrusted content previews from application privileges, scripts and external resource loading. — HTML preview in a `sandbox=""` iframe (no scripts), images via data URLs (`006ee60`).
- [ ] Apply bounds to request bodies, decompression, parsing, files, queues and background resources. — *Progress:* body capture limit, 8 MiB decompression cap per coding, bounded capture queue and scan client body cap (`92f8f7b`, `f768853`, `tests/test_proxy_content.py`).
- [x] Add dependency scanning, secret scanning, SBOM and release integrity checks. — `.github/workflows/security.yml`: pip-audit on the backend requirements, npm audit on the interface's runtime packages (high and critical) and the docs site (critical), gitleaks over each push or pull request (`.gitleaks.toml` allows only the test suites' made-up credentials), CycloneDX SBOMs for the backend and the interface kept as artifacts with their SHA-256; weekly scheduled run; Dependabot for pip, npm and Actions.
- [x] Define a security disclosure policy and document the supported deployment threat model. — `SECURITY.md` (private reporting through GitHub, supported versions, scope) and `docs/reference/threat-model.md` (supported deployment, assets, actors with their guarantees, what is not protected, where each guarantee is tested), in English and Russian.

### UX — Phantom design system [P0/P1]

- [x] Preserve the current black/neutral Phantom visual identity and vermillion Torii mark. — Kuro theme (`006ee60`).
- [x] Consolidate theme tokens, spacing, typography, focus styles, semantic colors and iconography. — `styles/tokens.css` mapped into Tailwind/shadcn-vue in `styles/app.css`; self-hosted fonts (`006ee60`).
- [ ] Validate contrast, font rendering, keyboard navigation and accessibility across all states.
- [ ] Use restrained rounded controls and panels; favor legibility over excessive density or decoration.
- [x] Implement resizable/collapsible panes, persisted layout preferences and compact workspace tabs. — sidebar, request panel, inspector, comparer and repeater splits; preferences only in localStorage (`006ee60`, `952c330`).
- [x] Build a consistent command palette, shortcut registry and contextual actions. — command palette (Ctrl/⌘ K) with navigation, actions, vaults and jumps; one shortcut registry (`utils/shortcuts.ts`) read by the rail, the palette and the Keyboard shortcuts sheet (`?`), tested in `shortcuts.spec.ts`; right-click and ⋯ menus on every object row from one item list per kind (`edd6cdd`, `utils/menus/`, `menus*.spec.ts`).
- [ ] Standardize virtualized tables, filters, sorting, loading, errors, empty states and confirmations.
- [x] Provide accessible light/dark or additional themes if supported by the design system, without hardcoded colors. — Dark, Light and System in Settings → Appearance, applied before first paint, contrast-checked, about 140 hardcoded colours turned into tokens (`37f3509`).
- [x] Use motion only when it improves clarity; respect reduced-motion preferences. — global `prefers-reduced-motion` rule plus per-component fallbacks (`006ee60`).
- [ ] Keep actual service state visible through compact indicators and diagnostics rather than decorative status elements. — *Progress:* Settings → Diagnostics shows every component as read now (Phase H); a compact indicator in the shell is still to come.

**Exit gate:** Real backend data is the source of truth. Authorization, isolation, migrations, cancellation and secret-redaction tests pass. No fake enabled controls or simulated scan progress remain in release-ready screens.
