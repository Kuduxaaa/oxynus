"""
Asset Intelligence (`docs/guides/assets.md`): pure logic with no I/O.

| Module | Concern |
|---|---|
| `types` | Asset types, review and scope states, sources, relations, history kinds |
| `limits` | Fixed bounds |
| `hosts` | Canonical hosts (IDNA, IPv6), registrable domains |
| `paths` | Normalized paths, `{id}` path templates, query names |
| `drafts` | Asset and relation drafts one piece of evidence yields |
| `keys` | Canonical key builders per type |
| `values` | Typed values written by a person (manual, import) |
| `structure` | The parents (host, domain, service) an asset implies |
| `fingerprints` | Technologies from response headers |
| `flow_evidence` | What one captured flow shows |
| `record_evidence` | What targets, scans and findings show |
| `scoring` | Scope state and aggregated confidence |
| `graph` | Graph walks, nodes, grouping and layout hints |
| `imports` | CSV / JSON inventories and OpenAPI descriptions |
"""
