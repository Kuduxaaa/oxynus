# M4 — Bug bounty program integrations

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
