# Upstream assessment: elementalsouls/Claude-BugHunter (for the Phantom Skills Engine)

Read-only review through the public GitHub REST API and raw.githubusercontent.com at a pinned commit. Nothing was cloned, installed or executed. All upstream text was treated as untrusted data. Phantom will not install or depend on this bundle; it is used only as an architectural reference.

`gh` was not installed on this machine, so the API was queried with anonymous `curl` (same read-only endpoints).

---

## 1. Repository facts

| Item | Value |
|---|---|
| Repo | https://github.com/elementalsouls/Claude-BugHunter |
| Default branch | `main` |
| **Pinned commit** | `9b7fc8dcf599a48f5f986971fdc62146a7f5a431` (2026-11-27T04:27:27Z, github-actions bot, "chore(assets): refresh star history chart") |
| Last human commit | `49cfc2aa8d87adf8fa3d540d2eea7aca02e9e3b4` (2026-11-27T02:38:27Z, Sachin Sharma) |
| Created | 2026-05-05 |
| Popularity | ~26.1k stars, ~2.7k forks (2026-11-28) |
| GitHub-detected license | MIT (`LICENSE` only; GitHub does not detect `LICENSE-CONTENT`) |
| Plugin version | 2.1.0 (`.claude-plugin/plugin.json`) |
| Topics | bug-bounty, claude-code, claude-skills, offensive-security, red-team, pentesting, ... |

### Tree summary at the pin (387 blobs)

| Path | Contents |
|---|---|
| `skills/` | 85 skill directories, each with a `SKILL.md`. Only `offensive-osint/` uses `references/` (15 files) and `scripts/` (3 Python files plus a bundled font). `offensive-osint/` and `osint-methodology/` also carry a `README.md`. |
| `commands/` | 16 slash-command Markdown files |
| `engine/` | Python "autopilot" engine (`engine.py`, `agent.py`, `scope.py`, `memory.py`, `verifier.py`, `diff.py`, `recon.py`, `osint.py`, `skill_map.py`, `state.py`, ...) plus about 35 tests |
| `cbh/` | `cbh` CLI (`cli.py`, `scope_import.py`, `data/skill_index.json`), published to PyPI |
| `mcp/hackerone/` | HackerOne API MCP server (`server.py`) |
| `research/reports/` | Scripts that harvest and classify disclosed reports from HackerOne, Bugcrowd and Intigriti, plus a citation verifier |
| `eval/` | Eval harness against PortSwigger labs, Juice Shop and a false-positive app (`fp_app.py`, `fp_cases.json`) |
| `docs/` | GitHub Pages site, `architecture.md`, `skills.md`, `credits.md`, `multi-harness.md`, `cbh-cli.md`, `disclosed-reports/*.md` (32 per-class pattern libraries), `verification/` (deliberately vulnerable lab apps and write-ups), `superpowers/` (design specs and plans) |
| `scripts/` | `install.sh` / `install.ps1`, `install-community-skills.*`, `hunt.sh` / `hunt.ps1`, `lint_skills.py`, `scan_identifiers.py` (leak guard), catalog and index generators, `refresh-cve-index.py`, `setup_harness_mcp.py` |
| `.claude-plugin/` | `plugin.json`, `marketplace.json` |
| `.github/` | CI (skill-lint, leak-guard, install-smoke, eval, publish), issue templates (including `false_positive.yml`), FUNDING |
| `.githooks/pre-commit` | A git hook. It is **not** a Claude Code hook. |
| Root | `LICENSE`, `LICENSE-CONTENT`, `NOTICE`, README, INSTALL, USAGE, ENGAGEMENTS, SECURITY, CONTRIBUTING, CHANGELOG, RELEASING, `pyproject.toml` |

### README claims (README.md, plugin.json)
- "85 skills, 16 slash commands, 681 disclosed-report patterns across 24 core vulnerability classes", plus enterprise identity and infrastructure attack matrices.
- `docs/disclosed-reports/README.md` reconciles these numbers. 681 counts distilled *patterns*. 433 counts *individually cited* reports, said to be content-verified by `research/reports/verify_citations.py`. Some per-skill counts were revised down (for example source-leak went from 31 to 7) because the earlier numbers had no backing corpus. **Treat the headline numbers as marketing, not as an audited fact.**
- Skills load automatically by topic through the `description` field. Install is as a Claude Code plugin or by copying files. A "multi-harness" mode copies the same `SKILL.md` files to Codex, OpenCode, Hermes and AntiGravity skill paths (`docs/multi-harness.md`).
- SECURITY.md says the bundle is for authorized use only and limited to the external attack surface. It explicitly excludes internal AD, C2, persistence and EDR evasion.

### Contributors (API `/contributors`)
`github-actions[bot]` 107 commits (star-history refreshes), `elementalsouls` 105, `injectifytest` 93, `rudycelekli` 55, `xiaolai` 5, `sushant-me` 3, and about 14 others with 1 to 2 commits each. Authorship is concentrated: two or three humans wrote most of it. `docs/credits.md` also names `@sseshachala` (PR #30, salvaged in #58).

---

## 2. Licensing and provenance (checked against the actual files)

### License files
| File | Identity | Copyright / licensor |
|---|---|---|
| `LICENSE` | Standard **MIT** text | "Copyright (c) 2026 Sachin Sharma" |
| `LICENSE-CONTENT` | Full, unmodified **CC BY 4.0 International** legal code. It has no licensor header and no scope statement inside the file. | Implied: Sachin Sharma |
| `NOTICE` | Short note: "dual-licensed: code under MIT ... documentation/skill content under CC BY 4.0" | — |
| `.claude-plugin/plugin.json` | `"license": "MIT"` (single value) | author Sachin Sharma |
| `skills/offensive-osint/scripts/assets/FONT-LICENSE.txt` | Archivo Black font, **SIL OFL 1.1**, Omnibus-Type | third party |

### The stated boundary (README.md "License" section)
- `*.py`, `*.sh` and other source files are MIT.
- `*.md` documentation, wordlists, regex catalogs and rubrics are CC BY 4.0.
- Requested credit: "Sachin Sharma / Claude-BugHunter", with a link back to the repository.

**The owner's understanding (MIT for code, CC BY 4.0 for docs and skills) matches README and NOTICE.** Other files in the repo contradict that boundary, so it is not clean. See the conflicts below.

### Conflicts and ambiguities (each needs care)
1. **`docs/credits.md` contradicts README.** Its "License notes" section says original work in the repo is MIT. Elsewhere it says "the original work in this repo ... is MIT-licensed". README says the Markdown content is CC BY 4.0.
2. **`CONTRIBUTING.md` §Licensing says contributions are licensed "under the same MIT license"**, with no mention of CC BY. Community Markdown contributions may therefore only be granted under MIT, so relicensing them as CC BY is not clearly backed.
3. **`NOTICE` contradicts `docs/credits.md` on vendoring.** NOTICE says the repo "does NOT redistribute upstream community skills directly". credits.md says 8 skills and 12 commands are "vendored directly ... as-is" from `shuvonsec/claude-bug-bounty`.
4. **Vendored upstream.** `shuvonsec/claude-bug-bounty` now redirects to `awarexone/Agentic-Bug-Hunter`. Its LICENSE is MIT, "Copyright (c) 2026 Claude Bug Bounty Hunter Contributors" (checked via API). The vendored files:
   - Skills: `bb-methodology`, `bug-bounty`, `triage-validation`, `report-writing`, `security-arsenal`, `web2-recon`, `web3-audit`, `meme-coin-audit`.
   - Commands: `/hunt`, `/recon`, `/scope`, `/triage`, `/validate`, `/report`, `/autopilot`, `/chain`, `/intel`, `/surface`, `/token-scan`, `/web3-audit`.
   - These have since been edited locally (each has an "Operator Notes (Claude-BugHunter)" section, and some have new sections such as the layer-ordering trap in `triage-validation`).
   - Result: **mixed licensing.** The base is MIT (Claude Bug Bounty Hunter Contributors). Local additions are MIT or CC BY 4.0 (Sachin Sharma) depending on which repo file you believe.
5. **"20 community-contributed skills (v3)"** (credits.md table) are not listed by name, so it is unclear which skills they are and who wrote them. Per CONTRIBUTING, their license is MIT.
6. **Content derived from third parties.** Each case is flagged with a recommended action:
   - **HackerOne disclosed reports.** These back the `hunt-*` skills and `docs/disclosed-reports/*.md`. The repo says they are "distilled + cited, never verbatim", with victims genericized and leaks checked by `scripts/scan_identifiers.py`. The reporters hold copyright in the original text, and HackerOne's terms govern reuse. Techniques themselves are not copyrightable. → Do not import. Phantom should cite primary sources itself if needed.
   - **HackTricks** is referenced in `bug-bounty`, `bb-local-toolkit`, `cloud-iam-deep` and `hunt-cloud-misconfig`. HackTricks carries its own license with non-commercial or other restrictions. → **Flag.** Anything derived from it is not safely CC BY.
   - **PayloadsAllTheThings, SecLists, jhaddix lists, nuclei-templates** are referenced (and payloads may be restated) in `bug-bounty`, `bb-local-toolkit`, `security-arsenal`, `offensive-osint/references/*` and `web2-recon`. They are mostly MIT, but provenance of any copied lists is unclear. → Excluded anyway (payload collections).
   - **AADInternals, hackingthe.cloud, pacu, peirates, vendor docs (Microsoft, Okta, VMware), PortSwigger research** feed the enterprise attack skills. → Excluded (offensive).
   - **Bugcrowd VRT** (`bugcrowd-reporting`). The VRT has its own license; verify it upstream before reusing taxonomy text. Reference it by name and link only.
   - **CVSS 3.1 / 4.0 tables** (`report-writing`, `triage-validation`). FIRST owns the CVSS specification and asks for attribution. Phantom should implement CVSS from FIRST's specification, not from these tables.
   - **Engagement-derived content** comes from the author's NDA/SoW engagements (ENGAGEMENTS.md, `authorized-engagement` sources). It is redacted, but the author cannot fully grant rights in client-derived material. Low risk for methodology lessons; avoid narrative copies.
   - **Archivo Black font** (OFL-1.1). Excluded, and not needed.

### What attribution requires, if Phantom adapts any content
- **CC BY 4.0 (§3(a)) requires:** the creator's name and any attribution parties ("Sachin Sharma / Claude-BugHunter"); a copyright notice; a notice referring to the license; a disclaimer notice; a URI or link to the material (repository URL plus the pinned commit); an **indication of changes** (for example "adapted and rewritten by Phantom"); and a link to CC BY 4.0. Phantom must add no DRM or extra terms that restrict reuse (§2(a)(5)(B): no additional or different terms that restrict recipients). Adapted material may carry Phantom's own license, but that license must not stop downstream recipients from complying with CC BY.
- **MIT (vendored base) requires:** keeping the copyright notice ("Claude Bug Bounty Hunter Contributors" and/or "Sachin Sharma") and the permission notice in "substantial portions".
- **Recommended Phantom practice:** for every adapted skill, record provenance in skill metadata: `upstream_repo`, `upstream_commit`, `upstream_path`, `upstream_license` (`CC-BY-4.0` + `MIT`), `copyright_holders`, `changes`. Ship a `THIRD_PARTY_NOTICES` entry carrying **both** the MIT notices (Sachin Sharma; Claude Bug Bounty Hunter Contributors) and the CC BY 4.0 attribution. This satisfies both readings of the ambiguous boundary.
- **Preferred path:** *implement independently*, rewriting the idea in Phantom's own words from general knowledge and primary sources (OWASP WSTG/ASVS, CWE, FIRST CVSS, NIST). Ideas and methods are not protected by copyright. Keep the provenance note anyway as a courtesy.

---

## 3. Inventory

### 3.1 SKILL.md format
- **Frontmatter** (counted across all 85): `name` (85), `description` (85), `sources` (85, a free-text provenance tag list such as `hackerone_public, portswigger_research`), `report_count` (70). `version` and `triggers` appear only in `offensive-osint` and `osint-methodology`.
- **No** fields for version history, license, author, dependencies, inputs/outputs, permissions or safety class.
- **Activation:** the agent harness auto-loads a skill when the `description` matches the topic. That is why descriptions are long keyword lists (up to 1,024 characters).
- **Lint** (`scripts/lint_skills.py`) checks:
  - frontmatter present and strict-YAML-safe;
  - `name` lowercase-hyphen, 64 characters or fewer;
  - `description` 1,024 characters or fewer;
  - body of 500 lines or fewer (a warning that points to a `references/` subfolder);
  - `sources:` present;
  - no control characters;
  - near-duplicate detection by shingles;
  - an identifier denylist (by hash) so client names cannot leak.
- **Progressive disclosure:** used only in `offensive-osint`. It has a lean `SKILL.md` (about 400 lines) and 15 `references/*.md` files loaded on demand. Many skills break the 500-line guideline: `osint-methodology` 1,704 lines, `bug-bounty` 1,604, `bb-local-toolkit` 1,558. `bug-bounty` and `bb-local-toolkit` share large duplicated blocks.
- **Common body pattern:** an opening rule, phases or gates, tables, checklists, "Lesson from an authorized engagement" boxes, "Related Skills & Chains" (cross-skill links), and "Operator Notes (Claude-BugHunter)".
- **Grounding sidecars:** `docs/disclosed-reports/hunt-<class>.md` holds citations, kept apart from the operational methodology.

### 3.2 Skills (85; lines from the fetched files; sizes in bytes from the tree)

**Methodology, validation, reporting and memory (13)**

| Skill | Lines / bytes | Origin | Purpose |
|---|---|---|---|
| `bb-methodology` | 513 / 29.6K | vendored + local | 5-phase non-linear workflow, engagement-mode confirmation, wide-vs-deep routing, false-positive discipline (marker, body-diff, statistical sample, loop rules) |
| `triage-validation` | 418 / 22.2K | vendored + local | 7-Question Gate, layer-ordering trap, 4 pre-submission gates (reality, impact, dedup, quality), never-submit list, chain-required table, kill-fast rules, pre-severity gate, retraction discipline |
| `report-writing` | 568 / 21.0K | vendored + local | H1/Bugcrowd/Intigriti/Immunefi templates, title formula, CVSS 3.1/4.0 quick reference, severity guide, downgrade counters, tone, steps-to-reproduce format |
| `bugcrowd-reporting` | 331 / 24.9K | original | VRT selection and fallback, severity-override paragraph, out-of-scope rebuttals, cross-referencing chained reports, QA-vs-prod targets, researcher hygiene |
| `evidence-hygiene` | 401 / 20.2K | original | Sensitive-data categories, cookie/PII redaction, HAR/PCAP sanitizing, screenshot discipline, capture order, file naming, post-submission rotation |
| `redteam-report-template` | 347 / 15.5K | original | Six-part finding format (Subject/Observations/Description/Impact/Recommendation/PoC), business severity table, status field (including "patched mid-engagement"), quality checks, audience translation, DOCX pipeline |
| `recon-scope-triage` | 89 / 7.5K | original | Ownership verification before testing: rejects same-name collisions, soft-404 control, quarantining, counts re-baselined |
| `regression-hunting` | 98 / 5.8K | original (sources: community) | Diff-based re-testing between snapshots: status flips, tech drift, new surface; the diff is deterministic |
| `mid-engagement-ir-detection` | 353 / 17.5K | original | Capture a baseline before testing, keep an append-only journal, record state-change deltas; a fix or WAF rule during testing is evidence, not a false positive |
| `exploit-completion` | 153 / 9.1K | original | Follow redirects, diff against a named expected outcome, change approach after N identical failures |
| `redteam-mindset` | 401 / 28.1K | original | "Do not stop" coverage directive, aggressive defaults, data-minimization boundary, stop conditions, engagement checklists |
| `hunt-dispatch` | 380 / 17.9K | original/community | `/hunt` router: 404 baseline, fingerprint, picks skill set; **subagent scope-inheritance rules**; privacy rules |
| `osint-methodology` | 1,704 / 94.4K | original | 5-stage OSINT pipeline, **29-type asset graph**, severity rubric, CVE/EPSS/KEV prioritization, plus people/crypto/image OSINT |

**Orchestrators and arsenals (6)**: `bug-bounty` (1,604 lines, vendored master orchestrator), `bb-local-toolkit` (1,558, personal variant of it), `security-arsenal` (912, payloads, bypass tables, wordlists, gf patterns), `web2-recon` (698, subfinder/httpx/katana pipeline), `offensive-osint` (399 + 15 refs + 3 scripts; refs include `breach-and-credentials.md`, `secret-validators.md`, `probes-and-wordlists.md`, `dork-corpus.md`, `severity-matrix.md`), `supply-chain-attack-recon` (648).

**Per-class `hunt-*` (58)**: api-misconfig, aspnet, ato, auth-bypass, brute-force, business-logic, cache-poison, captcha-bypass, cicd, clickjacking, cloud-misconfig, cors, csrf, deserialization, dispatch, dom, exceptional-conditions, file-upload, fintech-graphql, forgot-password, graphql, grpc, host-header, html-injection, http-smuggling, idor, jwt-crypto, k8s, laravel, ldap, lfi, llm-ai, mfa-bypass, misc, nextjs, nodejs, nosqli, ntlm-info, oauth, open-redirect, race-condition, rag-vector, rce, saml, session, shadow-api, sharepoint, source-leak, spa-api, springboot, sqli, ssrf, ssti, subdomain, tls-network, websocket, xss, xxe. Sizes range from 62 lines (`html-injection`) to 513 (`ssrf`). Each holds detection patterns, payloads, bypass tables and chain templates, plus a `report_count`.

**Enterprise and platform attack (8)**: `m365-entra-attack`, `okta-attack`, `cloud-iam-deep`, `vmware-vcenter-attack`, `enterprise-vpn-attack`, `apk-redteam-pipeline`, `ios-redteam-pipeline`, plus `hunt-sharepoint`, `hunt-aspnet` and `hunt-ntlm-info` (already counted in hunt-*).

**Web3 (2)**: `web3-audit` (10 DeFi bug classes, Foundry PoC template), `meme-coin-audit` (rug-pull detection).

### 3.3 Commands (16, `commands/*.md`, frontmatter `name` + `description`)
`/scope` (deterministic pre-flight check via `engine/scope.py`), `/triage`, `/validate`, `/report`, `/remember`, `/pickup`, `/memory-gc`, `/diff`, `/hunt`, `/autopilot` (autonomous loop with paranoid/normal/yolo checkpoints), `/recon`, `/surface`, `/chain` (A→B escalation chains), `/intel`, `/token-scan`, `/web3-audit`.

### 3.4 Agents, subagents and hooks
- There is **no `agents/` directory** and **no Claude Code hooks** (`plugin.json` has no `hooks` key; no `hooks/` folder).
- Subagents are used in two ways:
  - (a) `hunt-dispatch` and `/hunt` tell the harness to delegate work to subagents;
  - (b) `engine/agent.py` shells out to headless `claude -p` with `--allowedTools` for `Bash(curl:*)`, `Bash(python3:*)`, `Bash(jq:*)`, `Bash(openssl:*)`, `Bash(base64:*)` and Burp MCP tools (`mcp__burp__send_http1_request`, etc.), and parses a fenced JSON block from the reply.
- `.githooks/pre-commit` is only a git hook for repo hygiene.

### 3.5 Knowledge collections and references
- `docs/disclosed-reports/*.md`: 32 pattern libraries with citations.
- `skills/offensive-osint/references/*`: 15 files.
- `cbh/data/skill_index.json`: a generated skill catalog.
- `docs/recon-manifest.schema.json`: a JSON schema for recon output.
- `engine/skill_map.py`: tech → skill routing table.
- `docs/cve-coverage.md`.

### 3.6 Templates
- Report templates inside `report-writing`, `bugcrowd-reporting` and `redteam-report-template`.
- Engagement scaffold (`scripts/hunt.sh` / `hunt.ps1`) that creates `~/Targets/<name>/` with `CLAUDE.md`, `scope.md`, `findings/`, `evidence/`, `notes.md`.
- `engine/engagement.example.json`.
- `docs/automation/cve-refresh.yml.template`.
- GitHub issue templates, including `false_positive.yml`.

### 3.7 Scripts and executables (all excluded from runtime use)
- **Engine:** `engine/*.py`. Covers recon, OSINT, LLM dispatch, a verifier that replays requests, the memory ledger and diff.
- **`cbh` CLI:** `cbh/cli.py`, `cbh/scope_import.py`.
- **HackerOne MCP:** `mcp/hackerone/server.py`.
- **Scrapers:** `research/reports/harvest_*.py`.
- **Eval runners:** `eval/run_*.py`.
- **Lab apps:** `docs/verification/*/app.py` and a docker-compose lab.
- **Installers:** `scripts/install.*`, `install-community-skills.*` (fetches third-party skills when run).
- **Other scripts:** `hunt.*`, `setup_harness_mcp.py`, `refresh-cve-index.py`.
- **OSINT helpers:** `skills/offensive-osint/scripts/{dashboard.py, h1_reference.py, secret_scan.py}`.

### 3.8 Plugin manifest and installer
- `.claude-plugin/plugin.json` declares:
  - name, version 2.1.0 and `license: MIT`;
  - a `userConfig` block for a HackerOne API username and a sensitive token;
  - an `mcpServers.hackerone` entry that runs `python3 ${CLAUDE_PLUGIN_ROOT}/mcp/hackerone/server.py`.
- `marketplace.json` registers the `elementalsouls` marketplace.
- Installed skills are namespaced `claude-bughunter:`.

---

## 4. Concepts worth learning (paraphrased)

1. **Name the engagement mode first** (`bb-methodology` Part 0). What counts as a finding depends on the engagement type:
   - bug bounty: only demonstrated impact;
   - pentest: what the SoW says;
   - red team: hygiene and defensive observations count too;
   - audit: findings mapped to controls.
   Record the mode before starting and ask if it is unclear.
2. **Non-linear lifecycle.** Recon → map → find → prove → report, with free movement back to earlier phases. Each session starts with a stated goal and 1 to 2 selected classes. Choose between a wide sweep and deep focus using explicit signals.
3. **Contextual discovery and ownership** (`recon-scope-triage`). Treat an asset as not the target's until a concrete signal ties it to the target (org account, owned domain, publisher, exact email domain). Scanner keyword matches are noise. Quarantine collisions so the decision is auditable. Recount severities after triage, and report the false-positive rate of the recon feed itself.
4. **Finding-correctness discipline** (`bb-methodology` Part 4, `triage-validation`):
   - unique random markers, checked against a baseline response first;
   - a bypass needs a body difference, not just a different status code;
   - timing claims need n ≥ 10 interleaved samples per group;
   - loops must count their results;
   - the *layer-ordering trap*: a validation-style error does not prove auth passed. Re-test with the simplest well-formed body. A block at the edge or WAF is not an origin response;
   - server policy is not object state (a blocklist is not an existence oracle);
   - reflection is not execution.
5. **Validation gates.** Before calling a finding real, write a concrete step-by-step template: setup → exact request → result → impact → cost. If you cannot write it, drop the lead. Four gates follow: reality, impact, dedup, quality. Drop a lead quickly when it needs more than two preconditions, when "admin can do X" is the whole claim, when the behaviour is documented, or after 30 minutes with no reproduction.
6. **Pre-severity gate.** A High or Critical needs every stage of the chain validated, not one primitive in the middle. It also needs a one-sentence concrete outcome, two end-to-end reproductions, and no remaining gate such as a signature or audience check. Program history caps severity.
7. **Retraction discipline.** A finding that stops reproducing is recorded as retracted in an appendix: the original signal, the evidence that disproved it, why it looked real, and the date. It is never silently dropped. This shows methodological honesty.
8. **Duplicate review.** Before submitting, check the program's past disclosures, the target's issue tracker, recent disclosed reports and changelogs. For chained findings, file each separately and cross-reference them, unless they really are one bug.
9. **Evidence hygiene** (`evidence-hygiene`). Sensitive data falls into three groups:
   - your own secrets: always redact;
   - other users' PII: redact by default and keep only what proves the missing check;
   - metadata useful to a triager (trace IDs, test account IDs, operation names): leave visible.
   Sanitize HAR/PCAP files and then verify them. Keep a fixed capture order and file naming. Rotate test credentials after submission. Keep unredacted originals privately. Prove impact with the minimum data (3 records prove the bug as well as 3,000).
10. **Integrity and state changes during testing** (`mid-engagement-ir-detection`). Capture a baseline, keep an append-only journal, and log state deltas. If the target changes during testing (patch, WAF rule, block), the evidence captured before the change still stands, and the change itself confirms the finding and helps classify it.
11. **Severity and reporting.**
    - Lead with impact.
    - Use the title formula: class + location + actor + impact.
    - Assert only what was proven (no "could potentially").
    - Write steps to reproduce that a triager can copy and paste.
    - Pair the business severity table with CVSS.
    - Map to each platform's taxonomy (VRT) and use the closest match.
    - Translate the same finding for different audiences.
    - Use red-team status values: confirmed, patched mid-engagement, partial, suspected, out-of-band.
12. **Research memory** (`engine/memory.py`, `/remember`, `/pickup`, `/memory-gc`, `regression-hunting`):
    - an append-only ledger of confirmed findings and **negative results** (host, stack signature, class tested, nothing found);
    - a per-target rollup to resume work;
    - capture is opt-in;
    - size caps and rotation;
    - snapshot diffs between runs (new surface, status flips, tech drift);
    - the diff is a pure function, and the LLM only decides what to do with it.
13. **Deterministic guardrails outside the model** (`engine/scope.py`, `verifier.py`):
    - scope is enforced in code: deny wins, default deny, IDN/punycode normalized, fails closed on malformed input;
    - verification replays only idempotent GETs, stores redacted exchanges as evidence, and never promotes a finding or sets severity.
14. **Delegation safety** (`hunt-dispatch` "subagent scope inheritance"):
    - pass scope to delegated agents as an explicit data list;
    - hosts discovered mid-run are report-only until re-authorized;
    - deny action-shaped endpoints by verb before allowing anything;
    - spell out forbidden verbs instead of saying "read-only".
    The origin was a real incident where a "read-only" subagent created a live record.
15. **Skill hygiene as engineering** (`lint_skills.py`, `verify_citations.py`, `scan_identifiers.py`):
    - schema lint and size budgets;
    - required provenance (`sources`);
    - near-duplicate detection;
    - a denylist against client-identifier leaks;
    - citation checks;
    - false-positive eval cases (`eval/fp_cases.json`).

---

## 5. Mapping to what Phantom already has

The Phantom side was read from `docs/research-framework.md`, `docs/reports.md`, `docs/notes.md`, `docs/agent-permissions.md`, `docs/assets.md` and `backend/app/models/finding.py`.

| Upstream concept | Phantom today | Gap a native Skill could fill |
|---|---|---|
| Engagement mode, lifecycle | RAL lifecycle 01–10 (Scope → Retesting) in `docs/research-framework.md`; report templates `bug_bounty` / `pentest` / `executive` | A methodology skill per lifecycle stage. An engagement-mode field on the vault that drives which skills apply and which report template to use. |
| Deterministic scope | Vault scope enforced on the backend (Scope & Policy Engine, first form); MCP shares the same scope | A skill only *explains* and checks. Enforcement stays in code (upstream reached the same conclusion). |
| Ownership triage | Assets / Asset Intelligence (in progress: canonical keys, graph, imports, observations) | An "asset classification and ownership" skill. Ownership-confidence and quarantine states on assets. |
| Validation gates | Findings with severity/status including `duplicate`, `false_positive`, `duplicate_of_id`; report validation flags `unvalidated_finding`, `rejected_finding`, `no_evidence`, `secrets` | A finding-validation skill producing a structured checklist result attached to the finding (reproduce template, gates passed, preconditions count). |
| Correctness checks (marker, body-diff, layer order, timing) | Comparer (unified/byte views), Repeater, Intruder, proxy history with provenance | A false-positive-identification skill that points to Comparer/Repeater actions ("diff against baseline flow X"). Phantom can make the body-diff rule *one click*. |
| Pre-severity gate, CVSS | Findings store CVSS score as given ("CVSS vectors" listed under Not yet in reports.md) | A severity-assessment skill plus a CVSS calculator from FIRST's specification (independent). |
| Duplicate review | `is_duplicate` / `duplicate_of_id`; report warns `duplicate_finding` | A duplicate-review skill: internal (same asset + class + endpoint) and external (program disclosures, M4 integrations). |
| Retraction appendix | Status `false_positive`; report retest table maps it to "Not an issue" | A retraction section kind or template (original signal, disproving evidence, cause, date) linked to flows. |
| Evidence hygiene | Shared redaction service; MCP redaction policies; report `secrets` validation; HAR export | An evidence-collection skill covering capture order, naming, minimum data. Redaction stays in the service, which already detects secrets. "Evidence objects" are listed as Not yet in notes and reports. |
| State changes during testing | Proxy flows have provenance and timestamps; event bus | A regression and evidence-integrity skill: baseline snapshot, journal note template, state-delta note. |
| Reporting tone and templates | Report Studio: templates, guidance starters, validation, snapshots, executive/technical views | A professional-reporting skill feeding the template's starter guidance (title formula, impact-first, proven claims only). VRT/H1 mapping later (M4). |
| Research memory, negatives | Notes with `[[kind:id]]` links, backlinks, revisions, templates (`journal`, `hypothesis`, `checklist`, `timeline`, `finding`); RAL "Research Memory" standard | A research-memory skill plus a *negative result* object or note template (asset + stack + class → not confirmed), queryable per vault. |
| Regression diff | Comparer; assets snapshots (in progress); report retest section | A regression-verification skill that diffs asset/flow snapshots and retests fixed findings. |
| Delegation safety | Agent Bridge with grant sets (`testing.execute`, `sensitive`, ...) under design | Encode upstream's lessons as *permission defaults*: discovered hosts report-only, verb deny-list before allow, scope passed as data. These are enforced, not prompted. |
| Payload library | Payload collections (vault/global) | None. Upstream payload lists are excluded. |
| Skill lint, provenance | — | Skills Engine validators: schema, size budget, provenance required, license field, near-duplicate check, identifier leak check. |

---

## 6. Adoption matrix

Decisions: **AA** = Adapt with attribution, **II** = Implement independently, **EX** = Exclude. "License" uses the stated boundary: `MIT+CC` means a vendored MIT base (© Claude Bug Bounty Hunter Contributors) plus local edits (© Sachin Sharma, MIT or CC BY 4.0 depending on which file you believe). `CC*` means CC BY 4.0 per README but MIT per credits.md and CONTRIBUTING.

| Component | Upstream path | License | Category | Decision | Reason | Phantom target |
|---|---|---|---|---|---|---|
| Engagement-mode table, lifecycle phases, session goal, wide/deep routing | `skills/bb-methodology/SKILL.md` Parts 0–3 | MIT+CC | Methodology | II | Generic practice that already matches RAL stages; rewrite from RAL. No need to copy. | security research methodology |
| False-positive discipline (marker, body-diff, statistical sample, count your loop results) | `skills/bb-methodology/SKILL.md` Part 4 | MIT+CC | Validation | AA | High-value, concise rules. Adapt the structure with attribution, rewritten to point at Comparer/Repeater. Drop the shell/zsh specifics. | false-positive identification |
| 7-Question Gate, 4 pre-submission gates, kill-fast rules | `skills/triage-validation/SKILL.md` | MIT+CC | Validation | AA | Core validation method. Adapt as a structured checklist attached to findings. Remove payout framing ("loses money", "validity ratio"). | finding validation |
| Layer-ordering trap (validation error ≠ auth passed; edge ≠ origin) | `skills/triage-validation/SKILL.md` | MIT+CC (local addition, Sachin Sharma) | Validation | AA | Original and precise insight. Rewrite with a Phantom example. | false-positive identification |
| Pre-severity gate (full-chain validation, concrete outcome, 2× reproduction) | `skills/triage-validation/SKILL.md` | MIT+CC | Severity | AA | Directly supports severity integrity. | severity assessment |
| Never-submit / chain-required lists | `skills/triage-validation/SKILL.md` | MIT+CC | Triage | II | Program-dependent and dated. Phantom should make this per-program configuration (M4), not static text. | finding validation |
| Retraction discipline + entry template | `skills/triage-validation/SKILL.md` | MIT+CC | Reporting | AA | Fits Report Studio as a section kind; small and generic. | professional reporting |
| Dedup checklist | `skills/triage-validation/SKILL.md` Gate 2 | MIT+CC | Duplicate review | II | Phantom has internal dedup data (`duplicate_of_id`, assets). Build a native internal + external check. | duplicate review |
| CVSS 3.1/4.0 quick tables | `skills/report-writing/SKILL.md`, `skills/triage-validation/SKILL.md` | MIT+CC / FIRST spec | Severity | II | Implement from FIRST's specification; quick tables go out of date and can be inexact. | severity assessment |
| Report templates, title formula, proven-claims rule, tone, steps-to-reproduce format | `skills/report-writing/SKILL.md` | MIT+CC | Reporting | AA (principles only) | Writing principles are reusable. Report Studio already owns templates; feed its starter guidance. Remove "escalation language" aimed at payout disputes. | professional reporting |
| Business severity table, red-team status values, audience translation, quality checks | `skills/redteam-report-template/SKILL.md` | CC* | Reporting / severity | AA | The status values (confirmed / patched mid-test / partial / suspected) and audience translation fit the pentest template. Exclude the DOCX pipeline. | professional reporting, severity assessment |
| VRT fallback, severity-request paragraph, out-of-scope rebuttal templates | `skills/bugcrowd-reporting/SKILL.md` | CC* + Bugcrowd VRT terms | Reporting (platform) | II (later, M4) | Specific to one platform and to persuading triagers. Build per-integration and reference VRT directly. | professional reporting |
| Sensitive-data categories, redaction protocol, HAR/PCAP sanitize-then-verify, capture order, naming, post-submission rotation | `skills/evidence-hygiene/SKILL.md` | CC* | Evidence | AA | Strong evidence practice that matches Phantom's redaction service. Adapt the knowledge, keep enforcement in the service. Rewrite Burp/DevTools steps for Phantom. | evidence collection & integrity |
| Data-minimization boundary (prove the missing check, not volume) | `skills/redteam-mindset/SKILL.md` | CC* | Evidence / ethics | AA (this section only) | Sound principle. Keep it separate from the rest of the skill. | evidence collection & integrity, authorization & scope validation |
| "Do not stop" directive, aggressive defaults, no mid-engagement permission gates | `skills/redteam-mindset/SKILL.md` | CC* | Agent directive | EX | Conflicts with Phantom's permission model (Agent Bridge grants, user approval). It is an instruction to the agent that tells it to override caution. | — |
| Ownership verification, collision quarantine, soft-404 control, re-baselining | `skills/recon-scope-triage/SKILL.md` | CC* | Scope / assets | AA | Fits Asset Intelligence directly (ownership confidence, quarantine state). | asset classification, authorization & scope validation |
| Diff-based regression workflow, snapshot hygiene, "a lead is not a finding" | `skills/regression-hunting/SKILL.md` | CC* (sources say "community"; provenance unclear) | Regression | II | The concept is generic. Its text is tied to `cbh` commands. Build on Comparer and asset snapshots. | regression verification |
| Baseline → journal → state-delta method; "evidence captured before a fix still stands" | `skills/mid-engagement-ir-detection/SKILL.md` | CC* | Evidence integrity | AA (method only) | Useful for integrity and retest. Exclude WAF/attacker-detection tooling sections. | evidence collection & integrity, regression verification |
| Diff against a named expected outcome; change approach after N identical failures | `skills/exploit-completion/SKILL.md` | CC* | Validation | II | The useful part is a hypothesis-testing habit. The framing is about pushing exploits through. Rewrite as a hypothesis note practice. | research documentation |
| Subagent scope inheritance (scope as data, discovered hosts report-only, verb deny before allow, forbidden verbs named) | `skills/hunt-dispatch/SKILL.md` §subagent scope inheritance | CC* | Authorization | II | Phantom must *enforce* this in Agent Bridge grants and the scope engine, not prompt it. Credit the lesson in design docs. | authorization & scope validation |
| Privacy rules (never persist SoW, credentials, client ids) | `skills/hunt-dispatch/SKILL.md` §privacy | CC* | Privacy | II | Already in Phantom's redaction policies. Enforce it in the memory capture filter. | research memory |
| Fingerprint → skill routing | `skills/hunt-dispatch/SKILL.md`, `engine/skill_map.py` | CC*/MIT | Orchestration | II (concept) | A Phantom skill selector should key off asset tech observations, without Claude subagent routing. | asset classification |
| Asset graph (29 types), severity rubric, CVE/EPSS/KEV prioritization | `skills/osint-methodology/SKILL.md` (sections) | CC* | Assets / severity | II | Use as a cross-check for Phantom's asset model; prioritization from primary sources (FIRST EPSS, CISA KEV). People/crypto/image OSINT excluded. | asset classification, severity assessment |
| Remaining OSINT content: people, breach, dorks, identity fabric | `skills/osint-methodology/`, `skills/offensive-osint/**` | CC*, MIT scripts, OFL font | Offensive recon | EX | Credential/breach use (`references/breach-and-credentials.md`, `secret-validators.md`), people OSINT, executable helpers. | — |
| Per-class hunt skills (58) | `skills/hunt-*/SKILL.md` | CC* + third-party derived | Exploitation | EX | Payloads, bypass tables, exploit chains. Some text derived from HackerOne reports and HackTricks. | — |
| Defensive root cause and remediation per vulnerability class | (scattered in `hunt-*`, `docs/disclosed-reports/*`) | CC* + third-party | Defensive appsec | II | Write from OWASP ASVS/WSTG/Cheat Sheets and CWE, not from these files (provenance). | defensive appsec knowledge, remediation, secure code review |
| LLM/RAG and agentic threat lists | `skills/hunt-llm-ai/`, `skills/hunt-rag-vector/` | CC* | Threat modeling | II | Use OWASP LLM Top 10 2025 / Agentic primary sources. The skill text is attack-oriented. | threat modeling |
| Enterprise attack skills (M365, Okta, cloud IAM, vCenter, VPN, APK, iOS, supply chain) | `skills/{m365-entra-attack,okta-attack,cloud-iam-deep,vmware-vcenter-attack,enterprise-vpn-attack,apk-redteam-pipeline,ios-redteam-pipeline,supply-chain-attack-recon}/` | CC* + vendor-derived | Offensive | EX | Operational attack chains, credential spraying math, default credentials. | — |
| Orchestrators, arsenal, recon pipelines | `skills/{bug-bounty,bb-local-toolkit,security-arsenal,web2-recon}/` | MIT+CC, HackTricks/PATT-derived | Offensive automation / payloads | EX | Executable payload collections, tool pipelines, duplicated content, provenance unclear. | — |
| Web3 audit, meme-coin audit | `skills/web3-audit/`, `skills/meme-coin-audit/` | MIT+CC | Code audit | EX for now (II later) | Outside Phantom's current scope. A future smart-contract review skill should come from primary sources. | secure code review (future) |
| Commands `/triage`, `/validate`, `/report` | `commands/{triage,validate,report}.md` | MIT+CC | Workflow | II | Phantom actions or skills invoked from the UI/MCP, not slash commands. | finding validation, professional reporting |
| `/scope` + `engine/scope.py` rules (deny wins, default deny, IDN, CIDR, fail closed) | `commands/scope.md`, `engine/scope.py` | MIT | Authorization | II | Phantom already has scope enforcement. Use upstream's tests as a *checklist* of edge cases (IDN, backslash, IPv6, regex escapes, comments). Do not copy code. | authorization & scope validation |
| `/remember`, `/pickup`, `/memory-gc`, `engine/memory.py` (findings + negatives ledger, rotation) | `commands/{remember,pickup,memory-gc}.md`, `engine/memory.py` | MIT+CC / MIT | Memory | II | The negative-results ledger and resume view are good ideas. Phantom stores them as vault objects/notes, not JSONL under `~/.claude`. | research memory |
| `/diff`, `engine/diff.py` | `commands/diff.md`, `engine/diff.py` | MIT | Regression | II | Build on Comparer and asset snapshots. | regression verification |
| `engine/verifier.py` principles (replay only idempotent GET, reflection ≠ execution, evidence never promotes) | `engine/verifier.py` | MIT | Evidence | II | Good invariants for Phantom evidence capture. Replay goes through Phantom permissions. | evidence collection & integrity, finding validation |
| `/hunt`, `/autopilot`, `/recon`, `/surface`, `/chain`, `/intel`, `/token-scan`, `/web3-audit`; `engine/{engine,agent,recon,osint,attack_metrics,closure}.py` | `commands/*`, `engine/*` | MIT+CC / MIT | Offensive automation | EX | Autonomous attack loops, `claude -p` with `Bash(curl/python3)`, chain building. | — |
| HackerOne MCP server | `mcp/hackerone/server.py`, `plugin.json` mcpServers | MIT | Platform integration | EX (II under M4) | Depends on Claude Code. Phantom builds its own bounty integrations with approvals. | — |
| Report harvesting scrapers | `research/reports/harvest_*.py` | MIT | Data collection | EX | Platform ToS and provenance. | — |
| Citation verification idea | `research/reports/verify_citations.py`, `docs/disclosed-reports/README.md` | MIT / CC* | Knowledge quality | II (concept) | Skills Engine: every knowledge claim has a resolvable source; CI checks the links. | research documentation |
| Skill lint (schema, size budget, sources required, near-dup shingles, identifier denylist) | `scripts/lint_skills.py`, `scripts/scan_identifiers.py` | MIT | Skill tooling | II | Becomes Skills Engine validation, extended with license, version and safety-class fields. | (Skills Engine infrastructure) |
| False-positive eval cases | `eval/fp_app.py`, `eval/fp_cases.json` | MIT | Testing | II (concept) | Phantom should test its validation skills against its own false-positive fixtures (owner rule: no mocks; use real flows). | false-positive identification |
| Vulnerable lab apps | `docs/verification/**` | MIT | Labs | EX | Executable vulnerable code; not needed. | — |
| Plugin manifest, marketplace, installers, community-skill fetcher, harness MCP setup | `.claude-plugin/*`, `scripts/install*`, `scripts/setup_harness_mcp.py` | MIT | Distribution | EX | Depends on Claude Code / harness; the fetcher pulls third-party skills when run. | — |
| Engagement scaffold (`CLAUDE.md`, `scope.md`, `findings/`, `evidence/`) | `scripts/hunt.sh`, `scripts/hunt.ps1` | MIT | Workspace | EX | Phantom's vault already is the engagement workspace. | — |
| Banner, sponsors, star history, Archivo font | `assets/*`, `skills/offensive-osint/scripts/assets/*` | MIT / OFL-1.1 | Media | EX | Irrelevant. | — |

---

## 7. Provider-specific dependencies and how Phantom should differ

### Upstream ties
- **Claude Code plugin format.** The bundle depends on `.claude-plugin/plugin.json`, `marketplace.json`, `${CLAUDE_PLUGIN_ROOT}`, `userConfig` and the `claude-bughunter:` namespace.
- **Install paths.** `~/.claude/skills/`, `~/.claude/commands/` and `~/.claude/bughunter/memory/`. Multi-harness copies go to `~/.agents/skills/`, `~/.hermes/skills/` and `~/.gemini/config/skills/`.
- **Slash commands** (`commands/*.md`) are a Claude Code feature. `docs/multi-harness.md` itself says commands, the marketplace and `hunt-dispatch` subagent routing do not port.
- **Activation by description.** A skill loads when the model matches its description. That is nondeterministic and cannot be audited per action. It also pushes descriptions to become keyword dumps.
- **Tool names inside content:** `Bash(curl:*)`, `mcp__burp__send_http1_request`, `mcp__burp__get_collaborator_interactions`, `claude -p --mcp-config --strict-mcp-config --allowedTools`, a fixed model id (`claude-sonnet-4-6`) in `engine/agent.py`.
- **Burp Suite + MCP extension** is assumed to be the HTTP layer.
- **`CLAUDE.md`** is generated per target by the hunt scaffold.
- **Structured output** is parsed from a fenced JSON block in model text.

### How a native, provider-independent Phantom skill model should differ
1. **Skill = versioned research object in the vault/global library**, not a file in a dot-directory. Suggested fields:
   - `id`, `slug`, `semver`, `title`, `summary`;
   - `category` (from the target list above);
   - `lifecycle_stages` (RAL 01–10), `applies_to` (object kinds, asset tech tags);
   - `inputs` / `outputs` (typed against the Research Object Model);
   - `required_grants` (Agent Bridge resources/actions);
   - `safety_class` (knowledge-only / read-only actions / testing);
   - `provenance` (`upstream_repo`, `commit`, `path`, `license`, `copyright`, `changes`);
   - `sources` (primary references);
   - `revisions`.
2. **Explicit, deterministic binding instead of description matching.** A skill is offered when the research context calls for it, for example: finding status `triaging` → finding-validation skill; report in draft → reporting skill; new asset → classification skill. Agents and humans see the same suggestion. Description text is for humans and for ranking only.
3. **Progressive disclosure as structure.** A short core (rules and checklist) plus referenced sections loaded by id, with token budgets enforced by the engine. Upstream gestures at this with `references/` but only one skill uses it.
4. **Outputs are structured.** A validation run produces a checklist result object linked to the finding (gates passed/failed, evidence flow ids, reviewer, actor `user`/`agent`). Nothing is parsed from fenced JSON in prose.
5. **Tools are Phantom capabilities, not provider tool names.** Skills reference Phantom actions (Comparer diff, Repeater send, report validate). The Agent Bridge maps those actions to each provider's function calling. Permissions are checked by grants, not written into skill text.
6. **Enforcement never lives in skill text.** Scope, redaction, no external submission and verb deny-lists are backend policy. A skill can only explain them. Upstream learned this too (`engine/scope.py` exists because prompts failed).
7. **No executables in skills.** Skills are knowledge plus declarative checklists that reference built-in actions. No scripts, no installers, no network fetch at install time.
8. **Memory belongs to the vault.** Notes and objects with `[[links]]`, revisions and redaction, never a global home-directory ledger that mixes clients. Negative results are first-class.
9. **Lint and CI for skills.** Schema, size budgets, required provenance and license fields, near-duplicate detection, identifier-leak scan, link resolution, and an evaluation fixture set per skill.

---

## 8. Risks

### License
- The README/NOTICE vs credits.md/CONTRIBUTING contradiction (CC BY vs MIT for Markdown), plus the vendored MIT base under different copyright holders.
- **Mitigation:** implement independently by default. Where you adapt, attribute both holders and both licenses, pin commit `9b7fc8d`, and state the changes.
- Unidentified "20 community-contributed skills" mean unknown authorship.
- Text possibly derived from HackerOne reports, HackTricks (its own restrictive license), PayloadsAllTheThings/SecLists, Bugcrowd VRT and the CVSS tables (FIRST).
- Engagement-derived material from NDA/SoW work.

### Content that steers agent behaviour (prompt-injection risk)
- `redteam-mindset` "DO NOT STOP — primary directive" tells the agent to skip permission gates in the middle of an engagement once a mode is chosen and to default to aggressive behaviour. Loaded into a Phantom agent, it would work directly against Agent Bridge approvals. **Exclude.**
- The same bias appears in `bb-methodology` Part 4, which says not to use its discipline rules to justify stopping early, and in the "pushback protocol" when asked to "find more". **Do not import them.**
- `/autopilot --yolo` and an engine that runs `claude -p` with shell tools show the bundle is built for autonomous execution.
- `hunt-llm-ai` and others contain literal prompt-injection strings, such as an "ignore previous instructions ..." test payload at `skills/hunt-llm-ai/SKILL.md` line 34. If any such skill text were fed to Phantom's agent, the text could act as instructions. Skills Engine content must be treated as data, and imported text should be scanned for imperative agent directives.
- Persuasion templates in `bugcrowd-reporting` (out-of-scope rebuttals) and the "escalation language" in `report-writing` push toward overclaiming. Use with care.

### Outdated or unsafe guidance
- CVSS quick-score tables and "typical scores by class" are approximate and go out of date.
- The never-submit lists depend on each program and change over time.
- Model ids are hard-coded.
- Tool names are pinned to Burp MCP versions.
- Platform UI steps (Bugcrowd form mechanics, Burp/DevTools screenshots) will go out of date.
- Counting claims were already revised once (681/433).
- Some guidance is unsafe outside authorized settings: test-account passwords visible in screenshots, credential-spraying math, default-credential lists, secret validators. **Excluded.**

### Supply chain
- `install-community-skills.*` fetches third-party skills when run.
- `plugin.json` launches a Python MCP server with an API token.
- The repo is popular and fast-moving (commits several times a day). Any adaptation must pin a commit and be re-reviewed before it is refreshed.

### Scope drift
Most of the bundle (about 70 of 85 skills) is offensive and operational. Phantom's useful extraction is roughly 12 to 15 methodology, validation, evidence, reporting and memory concepts. Importing more would conflict with the owner's exclusion rules.
