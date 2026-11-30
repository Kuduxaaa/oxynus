# M9 — Distribution, community & optional commercial services

### RELEASE — Developer and researcher experience [P1/P2]

- [ ] Reproducible setup and upgrades on supported operating systems.
- [ ] Package dependencies with pinned, documented versions; evaluate desktop packaging after core service contracts stabilize.
- [x] Provide first-run setup: language, theme, first vault and agent connection at `/welcome`, shown while `GET /system/setup` reports it pending (`POST /system/setup/complete`, user only).
- [ ] Provide a sample lab workspace and contextual onboarding.
- [x] Publish user guides for Proxy, Scanner, Vaults, Programs, Reports, MCP and supported integrations. — English and Russian guides for the proxy (`docs/guides/proxy/`), scans, vaults, bug bounty programs, Report Studio, MCP and agents (`docs/agents/`), model providers and the research browser, built and checked by the Docs workflow.
- [ ] Add migration guides, changelogs, release notes, compatibility matrix and known limitations.
- [x] Establish contribution guidelines, issue templates, code style and test requirements. — CONTRIBUTING.md (license and CLA, setup, code style, tests, pull requests), issue forms for bugs and features that keep secrets and target data out, a private route for vulnerabilities, and a pull request checklist (`.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md`).
- [ ] Provide signed release artifacts where feasible and a security update process.
- [x] Document support channels and optional privacy-respecting, opt-in diagnostics. — The support page names the issue tracker (with issue forms), the private vulnerability route and Settings > Diagnostics, whose report is only shown and copied by the user; Phantom sends no telemetry (`docs/support.md`, `PSettingsDiagnostics.vue`, `GET /system/diagnostics`, user only).

### HOSTED — Optional paid services [P3]

- [ ] Validate demand with design partners before introducing recurring infrastructure costs.
- [ ] Evaluate paid collaboration, secure synchronization, managed research data storage and bounded AI assistance as independent value propositions.
- [ ] Measure real cost per user and task, storage, provider usage and support burden.
- [ ] Provide metering, explicit quotas, usage visibility and cancellation controls before any paid beta.
- [ ] Document data handling, retention, acceptable use, support and refund policies.
- [ ] Keep the core source-available and free for individual researchers under PCL-1.0 (versions up to `c1138dd` stay MIT); review licensing for new components and dependencies.
- [ ] Introduce subscriptions only after usage economics, reliability and security requirements have been validated.
