# M2 — Research utilities & browser integration

### UTIL — Message and data utilities [P1]

- [x] Decoder: common encodings, text/binary transformations, format detection and reversible transformation history. — Proxy → Decoder, offline in the browser: URL, Base64/Base64url, Base32, hex, HTML entities, Unicode escapes, quoted-printable, gzip/zlib/raw deflate, JSON, text and hash steps on bytes; suggested next steps; undo/redo; memory only (`c065479`, `docs/guides/decoder.md`, `decoderCodecs.spec.ts`, `decoderChain.spec.ts`).
- [x] Comparer: text, bytes, headers and structured JSON differences with side-by-side and unified views. — *Progress:* side-by-side text diff with inline character changes, ignored headers, whitespace option, JSON formatting and folding (`bc6787a`, `5a51ca1`, `src/utils/__tests__/diff.spec.ts`); unified view (`-` before `+` per change, hunk headers, folded context, inline marks) and Bytes view (hex + ASCII, 16 bytes a row, differing bytes highlighted, virtualized, credential bytes masked), comparisons kept by the backend (`docs/guides/comparer.md`) (`edfb9b9`). Byte comparison is positional.
- [x] Token Inspector: offline JWT structure inspection, expiry and claim visualization; no secret guessing or automatic credential acquisition. — Token tab of the Decoder: live validity countdown, registered claims explained, header and unverified signature, notes for `alg: none`, HS* and key references (never fetched), JWE header only (`c065479`, `decoderJwt.spec.ts`).
- [x] Randomness Analyzer (Sequencer-style): statistical evaluation of authorized sample sets, confidence and clear interpretation limitations. — Sequencer tool in Proxy: tokens from a cookie, a response header or a body pattern over the flows a history search finds (vault-scoped, `http_evidence.read` for agents) or pasted; effective bits by position capped by sample size, duplicates, FIPS 140-2 tests where the alphabet encodes whole bits, a verdict that never exceeds what the sample supports, and stated limitations; statistics only, never the tokens (`app/core/sequencer/`, `test_sequencer_stats.py`, `test_sequencer_api.py`, `docs/guides/sequencer.md`).
- [ ] HTTP Logger: distinguish tool-generated requests, browser traffic and scan activity by source. — *Progress:* every flow records its source and history filters on it (`source:browser`, `source:repeater`, `source:intruder`, `source:import`, `test_history_search.py`); scan engine requests are kept in each scan's log, not in history.
- [ ] Request collections: organize, name, export and import reusable authorized request definitions.
- [ ] Payload library: reusable payload collections shared by Intruder, Repeater, signatures and every message viewer. — *Progress (`5e60241`):* backend done: global and vault collections with create, rename, duplicate, archive, delete, categories, tags and search (`test_payload_api.py`); import preview and TXT/CSV/JSON import with configurable and escaped separators, encoding detection and explicit trim, drop-empty and dedupe options (`test_payload_parsing.py`, `test_payload_transfer.py`); per-item provenance including flow selections, batch edit, bulk delete by ids and ranges, cursor pages over 20,000 items, resource limits and vault isolation (`test_payload_isolation.py`); TXT/JSON/CSV export; MCP tools with redaction (`test_mcp_payloads.py`). Open: list editor, import row and "Add to payloads" selection action in the interface, and migrating tags to the shared Tag model.
- [ ] Intruder workspace: review existing bounded parameter-test capability, results presentation, pause/cancel, resource quotas and authorization controls; enable only after policy and rate-limit tests pass. — *Progress (`b17a509`):* backend done (`docs/guides/intruder.md`): vault-owned attacks from a template or a history flow with `§` positions, escaping and auto-mark suggestions (`test_intruder_template.py`); sniper, battering ram, pitchfork and cluster bomb as lazy generators with exact totals (`test_intruder_strategies.py`); collection, inline, number and null sources with processing steps and bounded-regex matchers (`test_intruder_processing.py`, `test_intruder_payloads.py`); executor with bounded concurrency, token-bucket rate limits (per attack and global), jitter, timeouts, retries on network errors only, per-request scope and Host checks, the upstream TLS policy and capture body limits (`test_intruder_executor.py` against a local server); pause, resume, cancel, quotas, restart leaves attacks paused (`test_intruder_control.py`); keyset result pages with sort and filters, detail, save to history, CSV/JSON lines export under the export policy (`test_intruder_results.py`); vault isolation (`test_intruder_isolation.py`); 8 MCP tools with agent quotas, the user-only `intruder.agents` preview mode, the workstation guard and redaction (`test_mcp_intruder.py`). Open: the Intruder interface.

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
