# M9 — Distribution, community & optional commercial services

### RELEASE — Developer and researcher experience [P1/P2]

- [x] Reproducible setup and upgrades on supported operating systems. — One installer for Linux servers, run end to end in CI (install from built images, HTTPS, sign-in, backup, verify, restore, version); images built from pinned dependencies; `phantom update` backs up first, `phantom rollback` returns to the previous commit; supported and tested platforms listed (docs/reference/releases.md, docs/guides/deploy.md).
- [x] Package dependencies with pinned, documented versions; evaluate desktop packaging after core service contracts stabilize. — `backend/requirements.lock` pins every backend package for the image and CI's Python 3.12 job (ranges in `requirements.txt` tested on 3.14), `package-lock.json` for the interface and docs with `npm ci`; desktop packaging evaluated and deferred until the API, MCP and plugin contracts settle (docs/reference/releases.md).
- [x] Provide first-run setup: language, theme, first vault and agent connection at `/welcome`, shown while `GET /system/setup` reports it pending (`POST /system/setup/complete`, user only).
- [x] Provide a sample lab workspace and contextual onboarding. — The first-run onboarding (language, theme, first vault, connecting an agent) and a one-click sample lab vault from the empty Vaults page or the command palette: scoped to `lab.localhost` and `127.0.0.1` only, a target, three findings with CVSS, CWE and remediation, a Start here note linking them and a report draft, built through the normal services (`app/services/sample_vault.py`, `test_sample_vault.py`; docs/getting-started.md).
- [x] Publish user guides for Proxy, Scanner, Vaults, Programs, Reports, MCP and supported integrations. — English and Russian guides for the proxy (`docs/guides/proxy/`), scans, vaults, bug bounty programs, Report Studio, MCP and agents (`docs/agents/`), model providers and the research browser, built and checked by the Docs workflow.
- [x] Add migration guides, changelogs, release notes, compatibility matrix and known limitations. — Upgrade and rollback guide with how migrations behave, a supported-platforms matrix and known limitations (docs/guides/deploy.md, docs/reference/releases.md, docs/roadmap/status.md); a changelog with release notes for operators, kept as Unreleased until numbered releases start (docs/reference/changelog.md, English and Russian).
- [x] Establish contribution guidelines, issue templates, code style and test requirements. — CONTRIBUTING.md (license and CLA, setup, code style, tests, pull requests), issue forms for bugs and features that keep secrets and target data out, a private route for vulnerabilities, and a pull request checklist (`.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md`).
- [x] Provide signed release artifacts where feasible and a security update process. — Server images carry the commit label, SBOM and provenance attestations and a keyless cosign signature from the Deploy workflow, with the verification command; the security update path runs from a private report to a fixed commit, signed images and `phantom update` (docs/reference/releases.md, SECURITY.md).
- [x] Document support channels and optional privacy-respecting, opt-in diagnostics. — The support page names the issue tracker (with issue forms), the private vulnerability route and Settings > Diagnostics, whose report is only shown and copied by the user; Phantom sends no telemetry (`docs/support.md`, `PSettingsDiagnostics.vue`, `GET /system/diagnostics`, user only).

### HOSTED — Optional paid services [P3]

- [ ] Validate demand with design partners before introducing recurring infrastructure costs.
- [ ] Evaluate paid collaboration, secure synchronization, managed research data storage and bounded AI assistance as independent value propositions.
- [ ] Measure real cost per user and task, storage, provider usage and support burden.
- [ ] Provide metering, explicit quotas, usage visibility and cancellation controls before any paid beta.
- [ ] Document data handling, retention, acceptable use, support and refund policies.
- [ ] Keep the core source-available and free for individual researchers under PCL-1.0 (versions up to `c1138dd` stay MIT); review licensing for new components and dependencies.
- [ ] Introduce subscriptions only after usage economics, reliability and security requirements have been validated.
